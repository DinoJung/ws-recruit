'use client';

import { useEffect, useState } from 'react';
import { useRouter, usePathname } from 'next/navigation';
import Link from 'next/link';

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const router = useRouter();
  const pathname = usePathname();
  const [userName, setUserName] = useState<string | null>(null);

  useEffect(() => {
    const token = localStorage.getItem('access_token');
    if (!token) {
      router.push('/login');
    } else {
      // Decode user info or fetch from me api. Simplification here.
      setUserName('User');
    }
  }, [router]);

  const handleLogout = () => {
    localStorage.removeItem('access_token');
    router.push('/login');
  };

  return (
    <div className="min-h-screen bg-gray-100">
      <nav className="bg-white shadow-sm">
        <div className="mx-auto max-w-7xl px-4 flex justify-between h-16 items-center">
          <div className="flex items-center space-x-8">
            <h1 className="text-xl font-bold text-gray-900">AI 자소서</h1>
            <div className="hidden md:flex space-x-4">
              <Link href="/experiences" className={`px-3 py-2 rounded-md font-medium ${pathname.startsWith('/experiences') ? 'bg-gray-100 text-gray-900' : 'text-gray-600 hover:text-gray-900'}`}>
                경험 관리
              </Link>
              <Link href="/jobs" className={`px-3 py-2 rounded-md font-medium ${pathname.startsWith('/jobs') ? 'bg-gray-100 text-gray-900' : 'text-gray-600 hover:text-gray-900'}`}>
                채용공고
              </Link>
              <Link href="/generate" className={`px-3 py-2 rounded-md font-medium ${pathname.startsWith('/generate') ? 'bg-gray-100 text-gray-900' : 'text-gray-600 hover:text-gray-900'}`}>
                자소서 생성
              </Link>
            </div>
          </div>
          <div className="flex items-center space-x-4">
            {userName && <span className="text-gray-700">{userName}님</span>}
            <button
              onClick={handleLogout}
              className="text-sm bg-gray-200 hover:bg-gray-300 text-gray-800 px-4 py-2 rounded"
            >
              로그아웃
            </button>
          </div>
        </div>
      </nav>
      <main className="mx-auto max-w-7xl px-4 py-8">{children}</main>
    </div>
  );
}
