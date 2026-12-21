import {
  Body,
  Controller,
  Delete,
  Get,
  Param,
  ParseIntPipe,
  Patch,
  Post,
  Query,
  UseGuards,
} from '@nestjs/common';

import {
  ApiBearerAuth,
  ApiOperation,
  ApiTags,
} from '@nestjs/swagger';

import { Role } from '../../generated/prisma/enums';
import { CurrentUser } from '../auth/decorators/current-user.decorator';
import { Roles } from '../auth/decorators/roles.decorator';
import { JwtAuthGuard } from '../auth/guards/jwt-auth.guard';
import { RolesGuard } from '../auth/guards/roles.guard';
import { RateLimitGuard } from '../common/guards/rate-limit.guard';
import type { AuthenticatedUser } from '../auth/types/jwt-payload.type';

import { CreateRecipeDto } from './dto/create-recipe.dto';
import { RecommendByIngredientsDto } from './dto/recommend-by-ingredients.dto';
import { UpdateRecipeDto } from './dto/update-recipe.dto';
import { RecipesService } from './recipes.service';

@ApiTags('Recipes')
@Controller('recipes')
export class RecipesController {
  constructor(
    private readonly recipesService: RecipesService,
  ) {}

  @Post()
  @UseGuards(JwtAuthGuard, RolesGuard)
  @Roles(Role.ADMIN)
  @ApiBearerAuth()
  @ApiOperation({
    summary: 'Tạo món ăn và công thức',
  })
  create(
    @Body() dto: CreateRecipeDto,
  ) {
    return this.recipesService.create(dto);
  }

  @Get()
  @ApiOperation({
    summary: 'Lấy danh sách món ăn',
  })
  findAll(
    @Query('limit') limit?: string,
    @Query('q') q?: string,
  ) {
    const parsedLimit = limit ? Number(limit) : undefined;
    return this.recipesService.findAll({
      limit:
        parsedLimit && Number.isInteger(parsedLimit) && parsedLimit > 0
          ? parsedLimit
          : undefined,
      search: q,
    });
  }

  // ADMIN: lấy tất cả món kể cả DRAFT và ARCHIVED
  @Get('admin/all')
  @UseGuards(JwtAuthGuard, RolesGuard)
  @Roles(Role.ADMIN)
  @ApiBearerAuth()
  @ApiOperation({
    summary: 'ADMIN lấy toàn bộ món ăn',
  })
  findAllForAdmin() {
    return this.recipesService.findAllForAdmin();
  }

  @Post('recommendations/retrieve')
  @UseGuards(JwtAuthGuard, RateLimitGuard)
  @ApiBearerAuth()
  @ApiOperation({
    summary: 'Gợi ý Top-K món ăn qua pipeline truy hồi lai Python (BM25 + Semantic + RRF + Matching V2)',
  })
  recommendHybrid(
    @Body() dto: RecommendByIngredientsDto,
  ) {
    return this.recipesService.recommendHybrid(dto);
  }

  @Get('recommendations/by-pantry/me/hybrid')
  @UseGuards(JwtAuthGuard, RateLimitGuard)
  @ApiBearerAuth()
  @ApiOperation({
    summary: 'Gợi ý món ăn từ Bếp của tôi bằng pipeline truy hồi lai Python',
  })
  recommendHybridByMyPantry(
    @CurrentUser() user: AuthenticatedUser,
  ) {
    return this.recipesService.recommendHybridByPantry(user.id);
  }

  @Get('recommendations/by-pantry/me')
  @UseGuards(JwtAuthGuard)
  @ApiBearerAuth()
  @ApiOperation({
    summary: 'Gợi ý món ăn dựa trên nguyên liệu trong bếp của người dùng đang đăng nhập',
  })
  recommendByMyPantry(
    @CurrentUser() user: AuthenticatedUser,
  ) {
    return this.recipesService.recommendByPantry(user.id);
  }

    @Get('slug/:slug')
    @ApiOperation({
    summary: 'Lấy chi tiết món ăn theo slug',
    })
    findBySlug(
    @Param('slug') slug: string,
    ) {
    return this.recipesService.findBySlug(slug);
    }
  @Get(':id')
  @ApiOperation({
    summary: 'Lấy chi tiết món ăn',
  })
  findOne(
    @Param('id', ParseIntPipe) id: number,
  ) {
    return this.recipesService.findOne(id);
  }

  @Patch(':id')
  @UseGuards(JwtAuthGuard, RolesGuard)
  @Roles(Role.ADMIN)
  @ApiBearerAuth()
  @ApiOperation({
    summary: 'Cập nhật món ăn và công thức',
  })
  update(
    @Param('id', ParseIntPipe) id: number,
    @Body() dto: UpdateRecipeDto,
  ) {
    return this.recipesService.update(
      id,
      dto,
    );
  }

  @Delete(':id')
  @UseGuards(JwtAuthGuard, RolesGuard)
  @Roles(Role.ADMIN)
  @ApiBearerAuth()
  @ApiOperation({
    summary: 'Xóa món ăn',
  })
  remove(
    @Param('id', ParseIntPipe) id: number,
  ) {
    return this.recipesService.remove(id);
  }
}