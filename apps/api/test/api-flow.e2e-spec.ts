import { INestApplication, ValidationPipe } from '@nestjs/common';
import { Test, TestingModule } from '@nestjs/testing';
import request from 'supertest';
import { App } from 'supertest/types';

import { AppModule } from './../src/app.module';

describe('Web-am-thuc API Integration (e2e)', () => {
  let app: INestApplication<App>;
  let userToken: string;

  beforeAll(async () => {
    const moduleFixture: TestingModule = await Test.createTestingModule({
      imports: [AppModule],
    }).compile();

    app = moduleFixture.createNestApplication();
    app.setGlobalPrefix('api/v1');
    app.useGlobalPipes(
      new ValidationPipe({
        whitelist: true,
        forbidNonWhitelisted: true,
        transform: true,
      }),
    );
    await app.init();
  });

  afterAll(async () => {
    await app.close();
  });

  it('POST /api/v1/auth/login rejects wrong password and accepts seeded user', async () => {
    await request(app.getHttpServer())
      .post('/api/v1/auth/login')
      .send({ email: 'tuan@bepviet.local', password: 'WrongPassword' })
      .expect(401);

    const res = await request(app.getHttpServer())
      .post('/api/v1/auth/login')
      .send({ email: 'tuan@bepviet.local', password: 'User123456' })
      .expect(201);

    expect(res.body.accessToken).toBeTruthy();
    expect(res.body.user.email).toBe('tuan@bepviet.local');
    userToken = res.body.accessToken;
  });

  it('GET /api/v1/pantry/me requires JWT and returns seeded pantry items', async () => {
    await request(app.getHttpServer()).get('/api/v1/pantry/me').expect(401);

    const res = await request(app.getHttpServer())
      .get('/api/v1/pantry/me')
      .set('Authorization', `Bearer ${userToken}`)
      .expect(200);

    expect(Array.isArray(res.body)).toBe(true);
    expect(res.body.length).toBeGreaterThanOrEqual(6);
  });

  it('GET /api/v1/recipes supports limit and slug lookup from PostgreSQL', async () => {
    const listRes = await request(app.getHttpServer())
      .get('/api/v1/recipes?limit=5')
      .expect(200);

    expect(listRes.body).toHaveLength(5);

    const detailRes = await request(app.getHttpServer())
      .get('/api/v1/recipes/slug/recipenlg-320')
      .expect(200);

    expect(detailRes.body.title).toBe('Fluffy White Icing');
  });

  it('GET /api/v1/recipes/recommendations/by-pantry/me protects pantry endpoint with JWT', async () => {
    await request(app.getHttpServer())
      .get('/api/v1/recipes/recommendations/by-pantry/me')
      .expect(401);

    const res = await request(app.getHttpServer())
      .get('/api/v1/recipes/recommendations/by-pantry/me')
      .set('Authorization', `Bearer ${userToken}`)
      .expect(200);

    expect(Array.isArray(res.body)).toBe(true);
    expect(res.body.length).toBeGreaterThan(0);
    expect(res.body[0]).toHaveProperty('matchPercentage');
  });

  it('POST /api/v1/recipes/recommendations/retrieve validates input and returns Top 5 Hybrid RAG results', async () => {
    await request(app.getHttpServer())
      .post('/api/v1/recipes/recommendations/retrieve')
      .send({ ingredients: [] })
      .expect(400);

    const res = await request(app.getHttpServer())
      .post('/api/v1/recipes/recommendations/retrieve')
      .send({
        ingredients: ['egg', 'flour', 'milk', 'sugar', 'butter'],
        topK: 5,
      })
      .expect(201);

    expect(res.body.retrievalMethod).toBe('HYBRID_RRF');
    expect(res.body.answerStatus).toBe('COMPUTED_FROM_INGREDIENTS');
    expect(res.body.results).toHaveLength(5);
    expect(res.body.results[0].recipe).toBeTruthy();
  });

  it('GET /api/v1/recipes/recommendations/by-pantry/me/hybrid uses user pantry with JWT', async () => {
    await request(app.getHttpServer())
      .get('/api/v1/recipes/recommendations/by-pantry/me/hybrid')
      .expect(401);

    const res = await request(app.getHttpServer())
      .get('/api/v1/recipes/recommendations/by-pantry/me/hybrid')
      .set('Authorization', `Bearer ${userToken}`)
      .expect(200);

    expect(res.body.retrievalMethod).toBe('HYBRID_RRF');
    expect(res.body.results).toHaveLength(5);
    expect(res.body.ingredients).toEqual(
      expect.arrayContaining(['egg', 'flour', 'milk', 'sugar', 'butter', 'onion']),
    );
  });
});
