import { NotFoundException } from '@nestjs/common';

import { PantryService } from './pantry.service';

describe('PantryService', () => {
  const mockPrisma = {
    user: {
      findUnique: jest.fn(),
    },
    ingredient: {
      findUnique: jest.fn(),
    },
    pantryItem: {
      findMany: jest.fn(),
      findFirst: jest.fn(),
      create: jest.fn(),
    },
  };

  let service: PantryService;

  beforeEach(() => {
    jest.clearAllMocks();
    service = new PantryService(mockPrisma as never);
  });

  it('returns pantry items for an existing user', async () => {
    mockPrisma.user.findUnique.mockResolvedValue({ id: 2, isActive: true });
    mockPrisma.pantryItem.findMany.mockResolvedValue([
      { id: 1, userId: 2, ingredientId: 10, ingredient: { name: 'egg' } },
    ]);

    const items = await service.findMine(2);

    expect(items).toHaveLength(1);
    expect(mockPrisma.pantryItem.findMany).toHaveBeenCalledWith(
      expect.objectContaining({ where: { userId: 2 } }),
    );
  });

  it('throws NotFoundException when pantry item is not owned or missing', async () => {
    mockPrisma.pantryItem.findFirst.mockResolvedValue(null);

    await expect(service.findOne(2, 999)).rejects.toThrow(NotFoundException);
  });
});
