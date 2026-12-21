'use client';

import Link from 'next/link';
import { FormEvent, useEffect, useState } from 'react';

import { authApiFetch } from '@/lib/api';
import { AUTH_CHANGED_EVENT, getAccessToken } from '@/lib/auth/token';
import type { Category, Recipe } from '@/types/recipe';

type HybridRecommendationItem = {
  rank: number;
  corpusId: string;
  title: string;
  slug: string | null;
  recipe: (Recipe & { category: Category }) | null;
  score: number | null;
  rrfScore: number | null;
  coverage: number;
  matchedIngredients: string[];
  missingIngredients: string[];
  nameFeasible: boolean;
  directions: string[];
};

type HybridRecommendationResponse = {
  query: string;
  ingredients: string[];
  retrievalMethod: string;
  answerStatus: string;
  answer: string;
  retrievalSeconds: number;
  results: HybridRecommendationItem[];
};

const PRESET_BASKETS: Array<{ label: string; ingredients: string }> = [
  { label: 'Bánh & Trứng sữa', ingredients: 'egg; flour; milk; sugar; butter' },
  { label: 'Thịt gà & Gia vị', ingredients: 'chicken; garlic; onion; butter; salt' },
  { label: 'Cà chua & Mì Ý', ingredients: 'tomato; garlic; onion; olive oil; pasta' },
];

function parseIngredientInput(raw: string): string[] {
  return raw
    .split(/[;,\n]+/)
    .map((item) => item.trim())
    .filter(Boolean);
}

export function RecommendClient() {
  const [ingredientsInput, setIngredientsInput] = useState('egg; flour; milk; sugar; butter');
  const [question, setQuestion] = useState('');
  const [hasToken, setHasToken] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<HybridRecommendationResponse | null>(null);

  useEffect(() => {
    const syncAuth = () => setHasToken(Boolean(getAccessToken()));
    syncAuth();
    window.addEventListener(AUTH_CHANGED_EVENT, syncAuth);
    return () => window.removeEventListener(AUTH_CHANGED_EVENT, syncAuth);
  }, []);

  async function handleRecommend(e?: FormEvent) {
    e?.preventDefault();
    const ingredients = parseIngredientInput(ingredientsInput);
    if (ingredients.length === 0) {
      setError('Vui lòng nhập ít nhất 1 nguyên liệu.');
      return;
    }

    if (!hasToken) {
      setError('Vui lòng đăng nhập để sử dụng tính năng gợi ý công thức AI.');
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const response = await authApiFetch<HybridRecommendationResponse>(
        '/recipes/recommendations/retrieve',
        {
          method: 'POST',
          body: JSON.stringify({
            ingredients,
            ...(question.trim() ? { question: question.trim() } : {}),
            topK: 5,
          }),
        },
      );
      setData(response);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Không thể tải gợi ý công thức từ máy chủ.',
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleRecommendFromPantry() {
    setLoading(true);
    setError(null);
    try {
      const response = await authApiFetch<HybridRecommendationResponse>(
        '/recipes/recommendations/by-pantry/me/hybrid',
      );
      setIngredientsInput(response.ingredients.join('; '));
      setData(response);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Không thể lấy gợi ý từ Bếp của tôi. Vui lòng kiểm tra nguyên liệu trong bếp.',
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-8">
      <section className="rounded-3xl border border-orange-100 bg-white p-6 shadow-sm">
        <form onSubmit={handleRecommend} className="space-y-4">
          <div>
            <label
              htmlFor="ingredients-input"
              className="block text-sm font-semibold text-stone-800"
            >
              Nguyên liệu hiện có (phân tách bằng dấu phẩy hoặc chấm phẩy)
            </label>
            <input
              id="ingredients-input"
              type="text"
              value={ingredientsInput}
              onChange={(e) => setIngredientsInput(e.target.value)}
              placeholder="Ví dụ: egg; flour; milk; sugar; butter"
              className="mt-2 w-full rounded-2xl border border-stone-200 bg-stone-50 px-4 py-3 text-sm text-stone-900 outline-none transition focus:border-orange-400 focus:bg-white"
            />
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-medium text-stone-500">Gợi ý nhanh:</span>
            {PRESET_BASKETS.map((preset) => (
              <button
                key={preset.label}
                type="button"
                onClick={() => setIngredientsInput(preset.ingredients)}
                className="rounded-full border border-orange-200 bg-orange-50 px-3 py-1 text-xs font-medium text-orange-700 transition hover:bg-orange-100"
              >
                {preset.label}
              </button>
            ))}
          </div>

          <div>
            <label
              htmlFor="question-input"
              className="block text-sm font-semibold text-stone-800"
            >
              Câu hỏi bổ sung (tuỳ chọn)
            </label>
            <input
              id="question-input"
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ví dụ: Món nào ít nguyên liệu thiếu nhất và cần chuẩn bị thêm gì?"
              className="mt-2 w-full rounded-2xl border border-stone-200 bg-stone-50 px-4 py-3 text-sm text-stone-900 outline-none transition focus:border-orange-400 focus:bg-white"
            />
          </div>

          <div className="flex flex-wrap items-center gap-3 pt-1">
            <button
              type="submit"
              disabled={loading}
              className="rounded-2xl bg-orange-500 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-orange-600 disabled:opacity-60"
            >
              {loading ? 'Đang truy hồi...' : 'Tìm công thức phù hợp'}
            </button>

            {hasToken ? (
              <button
                type="button"
                disabled={loading}
                onClick={handleRecommendFromPantry}
                className="rounded-2xl border border-orange-300 bg-orange-50 px-5 py-2.5 text-sm font-semibold text-orange-700 transition hover:bg-orange-100 disabled:opacity-60"
              >
                Gợi ý từ Bếp của tôi
              </button>
            ) : (
              <Link
                href="/login"
                className="rounded-2xl border border-stone-200 px-4 py-2.5 text-sm font-medium text-stone-700 transition hover:bg-stone-50"
              >
                Đăng nhập để dùng Bếp của tôi
              </Link>
            )}
          </div>
        </form>

        {error && (
          <div className="mt-4 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}
      </section>

      {data && (
        <div className="space-y-6">
          <section className="rounded-3xl border border-emerald-200 bg-emerald-50/70 p-6 shadow-sm">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="rounded-full bg-emerald-600 px-3 py-1 text-xs font-semibold text-white">
                  {data.retrievalMethod}
                </span>
                <span className="rounded-full bg-white px-3 py-1 text-xs font-medium text-emerald-800">
                  {data.answerStatus}
                </span>
              </div>
              <span className="text-xs text-stone-600">
                Thời gian truy hồi: {data.retrievalSeconds.toFixed(3)}s
              </span>
            </div>

            <h2 className="text-base font-bold text-stone-900">
              Tổng hợp theo bằng chứng nguyên liệu
            </h2>
            <p className="mt-2 whitespace-pre-line text-sm leading-relaxed text-stone-800">
              {data.answer}
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-xl font-bold text-stone-900">
              Top {data.results.length} công thức được đề xuất
            </h2>

            {data.results.map((item) => (
              <article
                key={`${item.rank}-${item.corpusId}`}
                className="rounded-3xl border border-orange-100 bg-white p-6 shadow-sm transition hover:border-orange-200"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-full bg-stone-900 px-2.5 py-0.5 text-xs font-bold text-white">
                        #{item.rank}
                      </span>
                      {item.recipe?.category?.name && (
                        <span className="rounded-full bg-orange-50 px-3 py-0.5 text-xs font-medium text-orange-700">
                          {item.recipe.category.name}
                        </span>
                      )}
                      {item.nameFeasible && (
                        <span className="rounded-full bg-emerald-100 px-3 py-0.5 text-xs font-semibold text-emerald-800">
                          Khả thi với nguyên liệu chính
                        </span>
                      )}
                    </div>

                    <h3 className="mt-2 text-lg font-bold text-stone-900">
                      {item.slug ? (
                        <Link
                          href={`/recipes/${item.slug}`}
                          className="transition hover:text-orange-600"
                        >
                          {item.title}
                        </Link>
                      ) : (
                        item.title
                      )}
                    </h3>
                  </div>

                  <div className="text-right">
                    <div className="text-lg font-bold text-orange-600">
                      {item.coverage.toFixed(1)}%
                    </div>
                    <div className="text-xs text-stone-500">
                      Độ phủ nguyên liệu
                      {item.rrfScore !== null && ` • RRF ${item.rrfScore.toFixed(4)}`}
                    </div>
                  </div>
                </div>

                <div className="mt-4 grid gap-4 md:grid-cols-2">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">
                      Đã có ({item.matchedIngredients.length})
                    </p>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {item.matchedIngredients.length > 0 ? (
                        item.matchedIngredients.map((ing) => (
                          <span
                            key={ing}
                            className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-800"
                          >
                            {ing}
                          </span>
                        ))
                      ) : (
                        <span className="text-xs text-stone-400">Chưa khớp</span>
                      )}
                    </div>
                  </div>

                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wide text-amber-700">
                      Cần bổ sung ({item.missingIngredients.length})
                    </p>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {item.missingIngredients.length > 0 ? (
                        item.missingIngredients.map((ing) => (
                          <span
                            key={ing}
                            className="rounded-full bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-800"
                          >
                            {ing}
                          </span>
                        ))
                      ) : (
                        <span className="text-xs font-medium text-emerald-700">
                          Đủ toàn bộ nguyên liệu
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                {item.directions.length > 0 && (
                  <div className="mt-4 border-t border-stone-100 pt-3">
                    <p className="text-xs font-semibold text-stone-600">
                      Tóm tắt cách làm:
                    </p>
                    <ol className="mt-1.5 list-inside list-decimal space-y-1 text-sm text-stone-700">
                      {item.directions.slice(0, 2).map((step, idx) => (
                        <li key={idx}>{step}</li>
                      ))}
                    </ol>
                  </div>
                )}

                {item.slug && (
                  <div className="mt-4">
                    <Link
                      href={`/recipes/${item.slug}`}
                      className="inline-flex items-center text-sm font-semibold text-orange-600 transition hover:text-orange-700"
                    >
                      Xem chi tiết món ăn →
                    </Link>
                  </div>
                )}
              </article>
            ))}
          </section>
        </div>
      )}
    </div>
  );
}
