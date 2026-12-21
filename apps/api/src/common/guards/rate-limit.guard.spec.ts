import { ExecutionContext, HttpException, HttpStatus } from '@nestjs/common';
import { RateLimitGuard } from './rate-limit.guard';

function makeContext(userId?: number, ip = '127.0.0.1'): ExecutionContext {
  return {
    switchToHttp: () => ({
      getRequest: () => ({
        user: userId ? { id: userId } : undefined,
        ip,
      }),
    }),
  } as unknown as ExecutionContext;
}

describe('RateLimitGuard', () => {
  const prevMax = process.env.RETRIEVAL_RATE_LIMIT_MAX;

  afterEach(() => {
    if (prevMax === undefined) {
      delete process.env.RETRIEVAL_RATE_LIMIT_MAX;
    } else {
      process.env.RETRIEVAL_RATE_LIMIT_MAX = prevMax;
    }
  });

  it('allows requests within quota and blocks with 429 when exceeded', () => {
    process.env.RETRIEVAL_RATE_LIMIT_MAX = '2';
    const guard = new RateLimitGuard();
    const ctx = makeContext(42);

    expect(guard.canActivate(ctx)).toBe(true);
    expect(guard.canActivate(ctx)).toBe(true);

    try {
      guard.canActivate(ctx);
      fail('Expected HttpException 429');
    } catch (err) {
      expect(err).toBeInstanceOf(HttpException);
      expect((err as HttpException).getStatus()).toBe(HttpStatus.TOO_MANY_REQUESTS);
    }
  });
});
