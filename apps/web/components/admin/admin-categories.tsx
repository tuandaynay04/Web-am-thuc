'use client';

import { FormEvent, useCallback, useEffect, useState } from 'react';

import { apiFetch, authApiFetch } from '@/lib/api';

type CategoryItem = {
  id: number;
  name: string;
  slug: string;
  description: string | null;
  createdAt: string;
  updatedAt: string;
};

function generateSlug(value: string): string {
  return value
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/đ/g, 'd')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
}

export function AdminCategories() {
  const [categories, setCategories] = useState<CategoryItem[]>([]);
  const [name, setName] = useState('');
  const [slug, setSlug] = useState('');
  const [description, setDescription] = useState('');
  const [editingId, setEditingId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadCategories = useCallback(async () => {
    try {
      setError(null);
      const data = await apiFetch<CategoryItem[]>('/categories');
      setCategories(data);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Không thể tải danh sách danh mục',
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadCategories();
  }, [loadCategories]);

  function handleNameChange(value: string) {
    setName(value);
    if (editingId === null) {
      setSlug(generateSlug(value));
    }
  }

  function startEdit(item: CategoryItem) {
    setEditingId(item.id);
    setName(item.name);
    setSlug(item.slug);
    setDescription(item.description ?? '');
    setError(null);
  }

  function resetForm() {
    setEditingId(null);
    setName('');
    setSlug('');
    setDescription('');
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const payload = {
        name: name.trim(),
        slug: slug.trim(),
        description: description.trim() || undefined,
      };
      if (editingId !== null) {
        await authApiFetch(`/categories/${editingId}`, {
          method: 'PATCH',
          body: JSON.stringify(payload),
        });
      } else {
        await authApiFetch('/categories', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
      }
      resetForm();
      await loadCategories();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Không thể lưu danh mục');
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(id: number) {
    setError(null);
    try {
      await authApiFetch(`/categories/${id}`, { method: 'DELETE' });
      if (editingId === id) {
        resetForm();
      }
      await loadCategories();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Không thể xóa danh mục');
    }
  }

  return (
    <div className="space-y-8">
      <div>
        <p className="text-sm font-semibold uppercase tracking-wider text-orange-500">
          Quản trị
        </p>
        <h1 className="mt-2 text-3xl font-bold text-stone-900">
          Quản lý danh mục
        </h1>
        <p className="mt-2 text-stone-500">
          Thêm, chỉnh sửa và quản lý danh mục phân loại công thức món ăn.
        </p>
      </div>

      <form
        onSubmit={handleSubmit}
        className="rounded-3xl border border-orange-100 bg-white p-6 shadow-sm space-y-4"
      >
        <h2 className="text-lg font-semibold text-stone-900">
          {editingId !== null ? 'Chỉnh sửa danh mục' : 'Thêm danh mục mới'}
        </h2>

        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="block text-sm font-medium text-stone-700">
              Tên danh mục
            </label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => handleNameChange(e.target.value)}
              placeholder="Ví dụ: Món tráng miệng"
              className="mt-1.5 w-full rounded-xl border border-stone-200 px-3.5 py-2.5 text-sm outline-none focus:border-orange-400"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-stone-700">
              Slug
            </label>
            <input
              type="text"
              required
              value={slug}
              onChange={(e) => setSlug(e.target.value)}
              placeholder="mon-trang-mieng"
              className="mt-1.5 w-full rounded-xl border border-stone-200 px-3.5 py-2.5 text-sm outline-none focus:border-orange-400"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-stone-700">
            Mô tả
          </label>
          <input
            type="text"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Mô tả ngắn về nhóm món ăn"
            className="mt-1.5 w-full rounded-xl border border-stone-200 px-3.5 py-2.5 text-sm outline-none focus:border-orange-400"
          />
        </div>

        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-2.5 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="flex items-center gap-3">
          <button
            type="submit"
            disabled={saving}
            className="rounded-xl bg-orange-500 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-orange-600 disabled:opacity-60"
          >
            {saving
              ? 'Đang lưu...'
              : editingId !== null
                ? 'Cập nhật danh mục'
                : '+ Thêm danh mục'}
          </button>

          {editingId !== null && (
            <button
              type="button"
              onClick={resetForm}
              className="rounded-xl border border-stone-200 px-4 py-2.5 text-sm font-medium text-stone-700 hover:bg-stone-50"
            >
              Hủy sửa
            </button>
          )}
        </div>
      </form>

      <div className="overflow-hidden rounded-3xl border border-orange-100 bg-white shadow-sm">
        {loading ? (
          <div className="p-8 text-stone-500">Đang tải danh mục...</div>
        ) : categories.length === 0 ? (
          <div className="p-8 text-stone-500">Chưa có danh mục nào.</div>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="border-b border-orange-100 bg-orange-50/50 text-xs font-semibold uppercase text-stone-600">
              <tr>
                <th className="px-6 py-3.5">Tên danh mục</th>
                <th className="px-6 py-3.5">Slug</th>
                <th className="px-6 py-3.5">Mô tả</th>
                <th className="px-6 py-3.5 text-right">Thao tác</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-100">
              {categories.map((cat) => (
                <tr key={cat.id} className="hover:bg-orange-50/20">
                  <td className="px-6 py-4 font-semibold text-stone-900">
                    {cat.name}
                  </td>
                  <td className="px-6 py-4 text-stone-500">{cat.slug}</td>
                  <td className="px-6 py-4 text-stone-600">
                    {cat.description ?? '—'}
                  </td>
                  <td className="px-6 py-4 text-right space-x-2">
                    <button
                      type="button"
                      onClick={() => startEdit(cat)}
                      className="rounded-lg border border-stone-200 px-3 py-1.5 text-xs font-medium text-stone-700 hover:bg-stone-50"
                    >
                      Sửa
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleDelete(cat.id)}
                      className="rounded-lg border border-red-200 px-3 py-1.5 text-xs font-medium text-red-600 hover:bg-red-50"
                    >
                      Xóa
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
