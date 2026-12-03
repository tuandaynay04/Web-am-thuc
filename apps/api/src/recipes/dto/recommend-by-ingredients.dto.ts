import { ApiProperty, ApiPropertyOptional } from '@nestjs/swagger';
import {
  ArrayMinSize,
  IsArray,
  IsInt,
  IsOptional,
  IsString,
  Max,
  MaxLength,
  Min,
} from 'class-validator';

export class RecommendByIngredientsDto {
  @ApiProperty({
    example: ['egg', 'flour', 'milk'],
    description: 'Danh sách tên nguyên liệu sẵn có',
  })
  @IsArray()
  @ArrayMinSize(1)
  @IsString({ each: true })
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
