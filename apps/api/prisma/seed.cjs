const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const bcrypt = require('bcrypt');
const { PrismaPg } = require('@prisma/adapter-pg');
const { PrismaClient } = require('../dist/generated/prisma/client.js');

// Load apps/api/.env if DATABASE_URL not already in environment
if (!process.env.DATABASE_URL) {
  const envPath = path.resolve(__dirname, '../.env');
  if (fs.existsSync(envPath)) {
    for (const line of fs.readFileSync(envPath, 'utf-8').split(/\r?\n/)) {
      const m = line.match(/^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$/);
      if (m && !process.env[m[1]]) process.env[m[1]] = m[2];
    }
  }
}

function toSlug(text, maxLen = 150) {
  const base = String(text)
    .normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
  const hash = crypto.createHash('sha1').update(String(text)).digest('hex').slice(0, 8);
  if (!base) return `item-${hash}`;
  const trimmed = base.slice(0, maxLen - 9).replace(/-+$/g, '');
  return `${trimmed}-${hash}`;
}

async function main() {
  const connectionString = process.env.DATABASE_URL;
  if (!connectionString) {
    throw new Error('DATABASE_URL is not set');
  }
  const adapter = new PrismaPg({ connectionString });
  const prisma = new PrismaClient({ adapter });

  try {
    const adminEmail = process.env.SEED_ADMIN_EMAIL?.trim();
    const adminPassword = process.env.SEED_ADMIN_PASSWORD;
    const userEmail = process.env.SEED_USER_EMAIL?.trim();
    const userPassword = process.env.SEED_USER_PASSWORD;

    let admin = null;
    if (adminEmail && adminPassword) {
      const adminHash = await bcrypt.hash(adminPassword, 12);
      admin = await prisma.user.upsert({
        where: { email: adminEmail },
        update: {},
        create: {
          email: adminEmail,
          passwordHash: adminHash,
          fullName: 'Quản trị viên',
          role: 'ADMIN',
        },
      });
    } else {
      admin = await prisma.user.findFirst({
        where: { role: 'ADMIN' },
        select: { id: true },
      });
      if (!admin) {
        throw new Error(
          'No ADMIN user found. Set SEED_ADMIN_EMAIL and SEED_ADMIN_PASSWORD in apps/api/.env before seeding.',
        );
      }
      console.log('SEED_ADMIN_EMAIL/SEED_ADMIN_PASSWORD not set; using existing ADMIN user.');
    }

    let demoUser = null;
    if (userEmail && userPassword) {
      const userHash = await bcrypt.hash(userPassword, 12);
      demoUser = await prisma.user.upsert({
        where: { email: userEmail },
        update: {},
        create: {
          email: userEmail,
          passwordHash: userHash,
          fullName: 'Người dùng thử nghiệm',
          role: 'USER',
        },
      });
    } else {
      console.log('SEED_USER_EMAIL/SEED_USER_PASSWORD not set; skipping demo user creation.');
    }

    const category = await prisma.category.upsert({
      where: { slug: 'recipenlg' },
      update: {},
      create: {
        name: 'Công thức RecipeNLG',
        slug: 'recipenlg',
        description: 'Kho công thức chuẩn hóa từ bộ dữ liệu RecipeNLG (corpus v1.0).',
      },
    });

    const corpusPath = path.resolve(__dirname, '../../../data/processed/recipenlg_canonical.json');
    const recipes = JSON.parse(fs.readFileSync(corpusPath, 'utf-8'));
    console.log(`Loaded ${recipes.length} recipes from corpus.`);

    // 1. Collect unique canonical ingredient names
    const ingMap = new Map();
    for (const r of recipes) {
      for (const item of r.normalized_ingredients || []) {
        const rawName = (item.canonical_name || item.original_text || '').trim();
        if (!rawName) continue;
        const name = rawName.slice(0, 150);
        if (!ingMap.has(name)) {
          ingMap.set(name, {
            name,
            slug: toSlug(name, 165),
          });
        }
      }
    }

    await prisma.ingredient.createMany({
      data: Array.from(ingMap.values()),
      skipDuplicates: true,
    });

    const dbIngredients = await prisma.ingredient.findMany({
      select: { id: true, name: true },
    });
    const ingIdByName = new Map(dbIngredients.map((i) => [i.name, i.id]));
    console.log(`Ingredients in DB: ${ingIdByName.size}`);

    // 2. Insert missing recipes
    const existingSlugs = new Set(
      (await prisma.recipe.findMany({ select: { slug: true } })).map((r) => r.slug),
    );

    let inserted = 0;
    for (const r of recipes) {
      const slug = `recipenlg-${r.source_row_id}`;
      if (existingSlugs.has(slug)) continue;

      const seenIngIds = new Set();
      const recipeIngs = [];
      for (const item of r.normalized_ingredients || []) {
        const name = (item.canonical_name || item.original_text || '').trim().slice(0, 150);
        const ingredientId = ingIdByName.get(name);
        if (!ingredientId || seenIngIds.has(ingredientId)) continue;
        seenIngIds.add(ingredientId);

        const qty =
          typeof item.quantity === 'number' && Number.isFinite(item.quantity) && item.quantity > 0
            ? Number(item.quantity.toFixed(2))
            : null;
        const unit = item.unit ? String(item.unit).trim().slice(0, 50) : null;
        const note = item.original_text ? String(item.original_text).trim().slice(0, 255) : null;

        recipeIngs.push({ ingredientId, quantity: qty, unit, note });
      }

      const steps = (r.directions || [])
        .map((s) => String(s).trim())
        .filter(Boolean)
        .map((instruction, idx) => ({
          stepNumber: idx + 1,
          instruction,
        }));

      if (recipeIngs.length === 0 || steps.length === 0) continue;

      const difficulty =
        steps.length >= 7 || recipeIngs.length >= 10
          ? 'HARD'
          : steps.length >= 4 || recipeIngs.length >= 6
            ? 'MEDIUM'
            : 'EASY';

      await prisma.recipe.create({
        data: {
          title: String(r.title).trim().slice(0, 200),
          slug,
          description: `Công thức từ RecipeNLG (ID gốc: ${r.source_row_id}, gồm ${recipeIngs.length} nguyên liệu).`,
          servings: 2,
          prepMinutes: 10,
          cookMinutes: 20,
          difficulty,
          status: 'PUBLISHED',
          categoryId: category.id,
          authorId: admin.id,
          ingredients: { create: recipeIngs },
          steps: { create: steps },
        },
      });
      inserted += 1;
    }

    // 3. Seed sample pantry items for demoUser if configured and empty
    if (demoUser) {
      const currentPantryCount = await prisma.pantryItem.count({
        where: { userId: demoUser.id },
      });
      if (currentPantryCount === 0) {
        const starterNames = ['egg', 'flour', 'milk', 'sugar', 'butter', 'onion'];
        for (const name of starterNames) {
          const ingredientId = ingIdByName.get(name);
          if (!ingredientId) continue;
          await prisma.pantryItem.upsert({
            where: {
              userId_ingredientId: {
                userId: demoUser.id,
                ingredientId,
              },
            },
            update: {},
            create: {
              userId: demoUser.id,
              ingredientId,
              quantity: 2,
              unit: 'unit',
            },
          });
        }
      }
    }

    const totalRecipes = await prisma.recipe.count();
    console.log(`Inserted ${inserted} new recipes. Total recipes in DB: ${totalRecipes}`);
  } finally {
    await prisma.$disconnect();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
