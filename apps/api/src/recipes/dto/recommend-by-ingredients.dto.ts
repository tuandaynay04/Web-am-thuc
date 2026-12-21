import { ApiProperty, ApiPropertyOptional } from '@nestjs/swagger';
import {
  ArrayMaxSize,
  ArrayMinSize,
  IsArray,
  IsInt,
  IsOptional,
  IsString,
  Max,
  MaxLength,
  Min,
  MinLength,
} from 'class-validator';

export class RecommendByIngredientsDto {
  @ApiProperty({
    example: ['egg', 'flour', 'milk'],
    description: 'Danh sách tên nguyên liệu sẵn có (tối đa 30)',
  })
  @IsArray()
  @ArrayMinSize(1)
  @ArrayMaxSize(30)
  @IsString({ each: true })
  @MinLength(1, { each: true })
  @MaxLength(100, { each: true })
  ingredients: string[];

  @ApiPropertyOptional({
    example: 'Find recipes using egg, flour, milk.',
    description: 'Câu hỏi hoặc mô tả thêm (tùy chọn)',
  })
  @IsOptional()
  @IsString()
  @MaxLength(500)
  question?: string;

  @ApiPropertyOptional({
    example: 5,
    description: 'Số công thức trả về (mặc định 5)',
  })
  @IsOptional()
  @IsInt()
  @Min(1)
  @Max(20)
  topK?: number;
}
