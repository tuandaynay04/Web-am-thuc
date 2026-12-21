import 'reflect-metadata';
import { GUARDS_METADATA } from '@nestjs/common/constants';
import { Reflector } from '@nestjs/core';
import { ExecutionContext } from '@nestjs/common';
import { Role } from '../../generated/prisma/enums';
import { RolesGuard } from '../auth/guards/roles.guard';
import { JwtAuthGuard } from '../auth/guards/jwt-auth.guard';
import { RateLimitGuard } from '../common/guards/rate-limit.guard';
import { RecipesController } from './recipes.controller';
import { UsersController } from '../users/users.controller';
import { CategoriesController } from '../categories/categories.controller';
import { IngredientsController } from '../ingredients/ingredients.controller';

describe('Admin RBAC & Retrieval Guards', () => {
  it('protects POST /recipes/recommendations/retrieve with JwtAuthGuard and RateLimitGuard', () => {
    const guards = Reflect.getMetadata(
      GUARDS_METADATA,
      RecipesController.prototype.recommendHybrid,
    );
    expect(guards).toEqual(expect.arrayContaining([JwtAuthGuard, RateLimitGuard]));
  });

  it('enforces ADMIN role on admin endpoints across controllers', () => {
    const adminMethods: Array<[object, string]> = [
      [RecipesController.prototype, 'findAllForAdmin'],
      [RecipesController.prototype, 'create'],
      [RecipesController.prototype, 'update'],
      [RecipesController.prototype, 'remove'],
      [UsersController.prototype, 'findAll'],
      [UsersController.prototype, 'create'],
      [CategoriesController.prototype, 'create'],
      [CategoriesController.prototype, 'update'],
      [CategoriesController.prototype, 'remove'],
      [IngredientsController.prototype, 'create'],
      [IngredientsController.prototype, 'update'],
      [IngredientsController.prototype, 'remove'],
    ];

    for (const [proto, method] of adminMethods) {
      const fn = (proto as Record<string, (...args: unknown[]) => unknown>)[method];
      const guards = Reflect.getMetadata(GUARDS_METADATA, fn);
      const roles = Reflect.getMetadata('roles', fn);
      expect(guards).toEqual(expect.arrayContaining([JwtAuthGuard, RolesGuard]));
      expect(roles).toEqual([Role.ADMIN]);
    }
  });

  it('RolesGuard denies USER and allows ADMIN', () => {
    const reflector = new Reflector();
    jest.spyOn(reflector, 'getAllAndOverride').mockReturnValue([Role.ADMIN]);
    const guard = new RolesGuard(reflector);

    const makeCtx = (role: Role) =>
      ({
        getHandler: () => ({}),
        getClass: () => ({}),
        switchToHttp: () => ({ getRequest: () => ({ user: { role } }) }),
      }) as unknown as ExecutionContext;

    expect(guard.canActivate(makeCtx(Role.USER))).toBe(false);
    expect(guard.canActivate(makeCtx(Role.ADMIN))).toBe(true);
  });
});
