import {
  CanActivate,
  ExecutionContext,
  HttpException,
  HttpStatus,
  Injectable,
} from '@nestjs/common';

type Bucket = {
  count: number;
  resetAt: number;
};

@Injectable()
export class RateLimitGuard implements CanActivate {
  private readonly windowMs = Number(
    process.env.RETRIEVAL_RATE_LIMIT_WINDOW_MS ?? 60_000,
  );

  private readonly maxRequests = Number(
    process.env.RETRIEVAL_RATE_LIMIT_MAX ?? 20,
  );

  private readonly buckets = new Map<string, Bucket>();

  canActivate(context: ExecutionContext): boolean {
    const req = context.switchToHttp().getRequest<{
      user?: { id?: number };
      ip?: string;
      headers?: Record<string, string | string[] | undefined>;
    }>();

    const userKey = req.user?.id
      ? `user:${req.user.id}`
      : `ip:${req.ip ?? 'unknown'}`;

    const now = Date.now();
    const existing = this.buckets.get(userKey);

    if (!existing || now >= existing.resetAt) {
      this.buckets.set(userKey, {
        count: 1,
        resetAt: now + this.windowMs,
      });
      return true;
    }

    if (existing.count >= this.maxRequests) {
      throw new HttpException(
        'Quá giới hạn truy vấn gợi ý công thức. Vui lòng thử lại sau ít phút.',
        HttpStatus.TOO_MANY_REQUESTS,
      );
    }

    existing.count += 1;
    return true;
  }
}
