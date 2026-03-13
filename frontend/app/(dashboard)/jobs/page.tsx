'use client';

import { useJobs } from '@/hooks/useJobs';
import Link from 'next/link';
import { useRouter } from 'next/navigation';

export default function JobsPage() {
  const { jobs, isLoading, error, remove } = useJobs();
  const router = useRouter();

  if (isLoading) return <div>로딩 중...</div>;
  if (error) return <div className="text-red-500">에러가 발생했습니다.</div>;

  const handleDelete = async (e: React.MouseEvent, id: string) => {
    e.preventDefault();
    if (confirm('정말로 이 채용공고를 삭제하시겠습니까?')) {
      try {
        await remove(id);
      } catch (err) {
        console.error('Failed to delete', err);
        alert('삭제에 실패했습니다.');
      }
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <h1 className="text-2xl font-bold text-gray-900">채용공고 관리</h1>
        <Link
          href="/jobs/new"
          className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-md font-medium"
        >
          새 공고 입력
        </Link>
      </div>

      {!jobs || jobs.length === 0 ? (
        <div className="bg-white rounded-lg shadow p-12 text-center text-gray-500">
          <p>등록된 채용공고가 없습니다. 첫 번째 공고를 입력해보세요!</p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {jobs.map((job) => (
            <Link 
              key={job.id} 
              href={`/jobs/${job.id}`}
              className="block bg-white rounded-lg shadow hover:shadow-md transition-shadow p-6 relative group"
            >
              <div className="mb-2">
                <span className="text-sm text-gray-500 font-medium">
                  {job.company_name}
                </span>
                <h2 className="text-lg font-bold text-gray-900 line-clamp-2 mt-1">
                  {job.position_title}
                </h2>
              </div>
              
              <div className="mt-4 flex justify-between items-center text-sm text-gray-500">
                <time dateTime={job.created_at}>
                  {new Date(job.created_at).toLocaleDateString("ko-KR", {
                    year: "numeric",
                    month: "long",
                    day: "numeric"
                  })}
                </time>
                <button
                  onClick={(e) => handleDelete(e, job.id)}
                  className="text-red-500 hover:text-red-700 opacity-0 group-hover:opacity-100 transition-opacity"
                >
                  삭제
                </button>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
