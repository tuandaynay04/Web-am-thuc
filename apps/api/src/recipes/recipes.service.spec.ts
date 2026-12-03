import {
  BadRequestException,
  NotFoundException,
  ServiceUnavailableException,
} from '@nestjs/common';
import { ConfigService } from '@nestjs/config';

import { RecipesService } from './recipes.service';

describe('RecipesService', () => {
  const originalFetch = global.fetch;

  const mockPrisma = {
    user: {
      findUnique: jest.fn(),
    },
    pantryItem: {
      findMany: jest.fn(),
    },
    recipe: {
      findMany: jest.fn(),
    },
  };

  const mockConfig = {
    get: jest.fn((key: string) =>
      key === 'RETRIEVAL_SERVICE_URL' ? 'http://127.0.0.1:8000' : undefined,
    ),
  };

  let service: RecipesService;

  beforeEach(() => {
    jest.clearAllMocks();
    service = new RecipesService(
      mockPrisma as never,
      mockConfig as unknown as ConfigService,
    );
  });

  afterEach(() => {
    global.fetch = originalFetch;
  });

  describe('recommendByPantry', () => {
    it('throws NotFoundException when user does not exist', async () => {
      mockPrisma.user.findUnique.mockResolvedValue(null);

      await expect(service.recommendByPantry(999)).rejects.toThrow(
        NotFoundException,
      );
    });

    it('throws BadRequestException when user is inactive', async () => {
      mockPrisma.user.findUnique.mockResolvedValue({ id: 2, isActive: false });

      await expect(service.recommendByPantry(2)).rejects.toThrow(
        BadRequestException,
      );
    });

    it('ranks cookable recipes first and computes matchPercentage', async () => {
      mockPrisma.user.findUnique.mockResolvedValue({ id: 2, isActive: true });
      mockPrisma.pantryItem.findMany.mockResolvedValue([
        { ingredientId: 1, quantity: '2', unit: 'pcs', ingredient: { id: 1, name: 'egg' } },
        { ingredientId: 2, quantity: '200', unit: 'g', ingredient: { id: 2, name: 'flour' } },
      ]);
      mockPrisma.recipe.findMany.mockResolvedValue([
        {
          id: 10,
          title: 'Simple Batter',
          slug: 'simple-batter',
          description: 'desc',
          imageUrl: null,
          servings: 2,
          prepMinutes: 5,
          cookMinutes: 10,
          difficulty: 'EASY',
          category: { id: 1, name: 'Test' },
          ingredients: [
            { ingredientId: 1, quantity: '1', unit: 'pcs', ingredient: { name: 'egg' } },
            { ingredientId: 2, quantity: '100', unit: 'g', ingredient: { name: 'flour' } },
          ],
        },
        {
          id: 11,
          title: 'Cake',
          slug: 'cake',
          description: 'desc',
          imageUrl: null,
          servings: 4,
          prepMinutes: 10,
          cookMinutes: 20,
          difficulty: 'MEDIUM',
          category: { id: 1, name: 'Test' },
          ingredients: [
            { ingredientId: 1, quantity: '1', unit: 'pcs', ingredient: { name: 'egg' } },
            { ingredientId: 3, quantity: '50', unit: 'g', ingredient: { name: 'sugar' } },
          ],
        },
      ]);

      const ranked = await service.recommendByPantry(2);

      expect(ranked).toHaveLength(2);
      expect(ranked[0].recipe.slug).toBe('simple-batter');
      expect(ranked[0].canCook).toBe(true);
      expect(ranked[0].matchPercentage).toBe(100);
      expect(ranked[1].canCook).toBe(false);
      expect(ranked[1].matchPercentage).toBe(50);
    });
  });

  describe('recommendHybrid', () => {
    it('rejects empty ingredient lists', async () => {
      await expect(
        service.recommendHybrid({ ingredients: ['   '] }),
      ).rejects.toThrow(BadRequestException);
    });

    it('throws ServiceUnavailableException when Python service is unreachable', async () => {
      global.fetch = jest.fn().mockRejectedValue(new Error('ECONNREFUSED'));

      await expect(
        service.recommendHybrid({ ingredients: ['egg', 'flour'] }),
      ).rejects.toThrow(ServiceUnavailableException);
    });

    it('maps Python retrieval results to PostgreSQL recipe slugs and scales coverage', async () => {
      global.fetch = jest.fn().mockResolvedValue({
        ok: true,
        json: async () => ({
          query: 'egg, flour',
          ingredients: ['egg', 'flour'],
          retrieval_method: 'HYBRID_RRF',
          answer_status: 'COMPUTED_FROM_INGREDIENTS',
          answer: 'Top recipe evidence summary.',
          retrieval_seconds: 0.042,
          results: [
            {
              rank: 1,
              recipe_id: '320',
              title: 'Fluffy White Icing',
              score: 0.85,
              rrf_score: 0.0301,
              coverage: 0.42857,
              matched_ingredients: ['egg', 'sugar'],
              missing_ingredients: ['vanilla'],
              name_feasible: false,
              directions: ['Beat egg whites.'],
            },
          ],
        }),
      } as unknown as Response);

      mockPrisma.recipe.findMany.mockResolvedValue([
        {
          id: 321,
          title: 'Fluffy White Icing',
          slug: 'recipenlg-320',
          category: { id: 1, name: 'Công thức RecipeNLG' },
        },
      ]);

      const res = await service.recommendHybrid({
        ingredients: ['egg', 'flour'],
        topK: 5,
      });

      expect(res.retrievalMethod).toBe('HYBRID_RRF');
      expect(res.answerStatus).toBe('COMPUTED_FROM_INGREDIENTS');
      expect(res.results).toHaveLength(1);
      expect(res.results[0]).toMatchObject({
        rank: 1,
        corpusId: '320',
        slug: 'recipenlg-320',
        coverage: 42.86,
        matchedIngredients: ['egg', 'sugar'],
        missingIngredients: ['vanilla'],
      });
      expect(res.results[0].recipe?.id).toBe(321);
    });
  });

  describe('recommendHybridByPantry', () => {
    it('returns NO_SUPPORTED_EVIDENCE when user pantry has no active items', async () => {
      mockPrisma.user.findUnique.mockResolvedValue({ id: 2, isActive: true });
      mockPrisma.pantryItem.findMany.mockResolvedValue([]);

      const res = await service.recommendHybridByPantry(2);

      expect(res.answerStatus).toBe('NO_SUPPORTED_EVIDENCE');
      expect(res.results).toEqual([]);
    });

    it('delegates pantry ingredients to recommendHybrid', async () => {
      mockPrisma.user.findUnique.mockResolvedValue({ id: 2, isActive: true });
      mockPrisma.pantryItem.findMany.mockResolvedValue([
        { ingredient: { name: 'egg' } },
        { ingredient: { name: 'milk' } },
      ]);
      const spy = jest
        .spyOn(service, 'recommendHybrid')
        .mockResolvedValue({
          query: 'egg, milk',
          ingredients: ['egg', 'milk'],
          retrievalMethod: 'HYBRID_RRF',
          answerStatus: 'COMPUTED_FROM_INGREDIENTS',
          answer: 'ok',
          retrievalSeconds: 0.01,
          results: [],
        });

      const res = await service.recommendHybridByPantry(2);

      expect(spy).toHaveBeenCalledWith({
        ingredients: ['egg', 'milk'],
        topK: 5,
      });
      expect(res.retrievalMethod).toBe('HYBRID_RRF');
    });
  });
});
