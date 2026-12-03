import { RecommendClient } from '@/components/recipes/recommend-client';

export default function RecommendPage() {
  return (
    <main className="mx-auto min-h-screen w-full max-w-5xl px-6 py-10">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-stone-900">
          Gợi ý công thức theo nguyên liệu
        </h1>
        <p className="mt-2 text-stone-600">
          Nhập các nguyên liệu bạn đang có hoặc lấy trực tiếp từ Bếp của tôi để truy
          hồi Top 5 món ăn phù hợp bằng hệ thống Hybrid RAG (BM25 + Semantic RRF).
        </p>
      </div>

      <RecommendClient />
    </main>
  );
}
