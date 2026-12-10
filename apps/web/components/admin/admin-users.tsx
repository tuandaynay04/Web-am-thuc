'use client';

import { FormEvent, useCallback, useEffect, useState } from 'react';

import { authApiFetch } from '@/lib/api';

type UserRow = {
  id: number;
  email: string;
  fullName: string;
  role: 'USER' | 'ADMIN';
  isActive: boolean;
  createdAt: string;
};

export function AdminUsers() {
  const [users, setUsers] = useState<UserRow[]>([]);
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadUsers = useCallback(async () => {
    try {
      setError(null);
      const data = await authApiFetch<UserRow[]>('/users');
      setUsers(data);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Không thể tải danh sách người dùng',
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadUsers();
  }, [loadUsers]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setSuccess(null);
    try {
      await authApiFetch('/users', {
        method: 'POST',
        body: JSON.stringify({
          email: email.trim(),
          fullName: fullName.trim(),
          password,
        }),
      });
      setEmail('');
      setFullName('');
      setPassword('');
      setSuccess('Đã tạo tài khoản người dùng mới.');
      await loadUsers();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Không thể tạo tài khoản người dùng',
      );
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-8">
      <div>
        <p className="text-sm font-semibold uppercase tracking-wider text-orange-500">
          Quản trị
        </p>
        <h1 className="mt-2 text-3xl font-bold text-stone-900">
          Quản lý người dùng
        </h1>
        <p className="mt-2 text-stone-500">
          Xem danh sách tài khoản trong hệ thống và tạo người dùng mới qua quyền ADMIN.
        </p>
      </div>

      <form
        onSubmit={handleSubmit}
        autoComplete="off"
        className="rounded-3xl border border-orange-100 bg-white p-6 shadow-sm space-y-4"
      >
        <h2 className="text-lg font-semibold text-stone-900">
          Tạo tài khoản mới
        </h2>

        <div className="grid gap-4 md:grid-cols-3">
          <div>
            <label htmlFor="admin-user-email" className="block text-sm font-medium text-stone-700">
              Email
            </label>
            <input
              id="admin-user-email"
              name="admin_create_email"
              type="email"
              required
              autoComplete="off"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="user@bepviet.local"
              className="mt-1.5 w-full rounded-xl border border-stone-200 px-3.5 py-2.5 text-sm outline-none focus:border-orange-400"
            />
          </div>

          <div>
            <label htmlFor="admin-user-fullname" className="block text-sm font-medium text-stone-700">
              Họ và tên
            </label>
            <input
              id="admin-user-fullname"
              name="admin_create_fullname"
              type="text"
              required
              autoComplete="off"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Nguyễn Văn A"
              className="mt-1.5 w-full rounded-xl border border-stone-200 px-3.5 py-2.5 text-sm outline-none focus:border-orange-400"
            />
          </div>

          <div>
            <label htmlFor="admin-user-password" className="block text-sm font-medium text-stone-700">
              Mật khẩu (tối thiểu 8 ký tự)
            </label>
            <input
              id="admin-user-password"
              name="admin_create_password"
              type="password"
              required
              minLength={8}
              autoComplete="new-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="mt-1.5 w-full rounded-xl border border-stone-200 px-3.5 py-2.5 text-sm outline-none focus:border-orange-400"
            />
          </div>
        </div>

        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-2.5 text-sm text-red-700">
            {error}
          </div>
        )}

        {success && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-700">
            {success}
          </div>
        )}

        <button
          type="submit"
          disabled={saving}
          className="rounded-xl bg-orange-500 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-orange-600 disabled:opacity-60"
        >
          {saving ? 'Đang tạo...' : '+ Tạo người dùng'}
        </button>
      </form>

      <div className="overflow-hidden rounded-3xl border border-orange-100 bg-white shadow-sm">
        {loading ? (
          <div className="p-8 text-stone-500">Đang tải danh sách người dùng...</div>
        ) : users.length === 0 ? (
          <div className="p-8 text-stone-500">Chưa có người dùng nào.</div>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="border-b border-orange-100 bg-orange-50/50 text-xs font-semibold uppercase text-stone-600">
              <tr>
                <th className="px-6 py-3.5">ID</th>
                <th className="px-6 py-3.5">Họ tên</th>
                <th className="px-6 py-3.5">Email</th>
                <th className="px-6 py-3.5">Vai trò</th>
                <th className="px-6 py-3.5">Trạng thái</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-100">
              {users.map((u) => (
                <tr key={u.id} className="hover:bg-orange-50/20">
                  <td className="px-6 py-4 text-stone-500">#{u.id}</td>
                  <td className="px-6 py-4 font-semibold text-stone-900">
                    {u.fullName}
                  </td>
                  <td className="px-6 py-4 text-stone-600">{u.email}</td>
                  <td className="px-6 py-4">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        u.role === 'ADMIN'
                          ? 'bg-orange-100 text-orange-800'
                          : 'bg-stone-100 text-stone-700'
                      }`}
                    >
                      {u.role}
                    </span>
                  </td>
                  <td className="px-6 py-4">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                        u.isActive
                          ? 'bg-emerald-50 text-emerald-700'
                          : 'bg-red-50 text-red-700'
                      }`}
                    >
                      {u.isActive ? 'Hoạt động' : 'Đã khóa'}
                    </span>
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
