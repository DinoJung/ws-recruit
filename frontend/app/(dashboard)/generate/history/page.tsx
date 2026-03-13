'use client';

import { useGeneration } from '@/hooks/useGeneration';
import { useJobs } from '@/hooks/useJobs';
import Link from 'next/link';

export default function GenerationHistoryPage() {
  const { list, error } = useGeneration();
  const { jobs } = useJobs();

  const getJobDetails = (jobId: string) => {
    const job = jobs?.find(j => j.id === jobId);
    return job ? `${job.company_name} - ${job.position_title}` : '알 수 없는 공고';
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'completed':
        return <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">완료됨</span>;
      case 'failed':
        return <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800">실패</span>;
      case 'processing':
      case 'pending':
        return <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">처리 중</span>;
      default:
        return <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-800">{status}</span>;
    }
  };

  const formatDate = (dateString: string) => {
    const d = new Date(dateString);
    return new Intl.DateTimeFormat('ko-KR', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    }).format(d);
  };

  if (error) {
    return <div className="text-center py-12 text-red-600">내역을 불러오는데 실패했습니다.</div>;
  }

  if (!list) {
    return (
      <div className="flex justify-center py-12">
        <svg className="animate-spin h-8 w-8 text-indigo-600" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
        </svg>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto py-8">
      <div className="flex justify-between items-center mb-8">
        <h1 className="text-2xl font-bold text-gray-900">자소서 생성 내역</h1>
        <Link 
          href="/generate"
          className="px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-indigo-600 hover:bg-indigo-700"
        >
          새 자소서 생성
        </Link>
      </div>

      <div className="bg-white shadow overflow-hidden sm:rounded-md">
        {list.length === 0 ? (
          <div className="px-4 py-12 text-center text-gray-500">
            생성 내역이 없습니다.
          </div>
        ) : (
          <ul className="divide-y divide-gray-200">
            {list.map((gen) => (
              <li key={gen.id}>
                <Link href={`/generate/${gen.id}`} className="block hover:bg-gray-50">
                  <div className="px-4 py-4 sm:px-6">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-3">
                        <p className="text-sm font-medium text-indigo-600 truncate">
                          {gen.question_type}
                        </p>
                        <span className="text-sm text-gray-500">•</span>
                        <p className="text-sm text-gray-900 truncate">
                          {getJobDetails(gen.job_posting_id)}
                        </p>
                      </div>
                      <div className="ml-2 flex-shrink-0 flex">
                        {getStatusBadge(gen.status)}
                      </div>
                    </div>
                    <div className="mt-2 sm:flex sm:justify-between">
                      <div className="sm:flex text-sm text-gray-500">
                        <p className="flex items-center">
                          목표: {gen.char_limit}자 | 어조: {
                            gen.tone === 'formal' ? '합쇼체' : 
                            gen.tone === 'semi-formal' ? '해요체' : '일반'
                          }
                        </p>
                      </div>
                      <div className="mt-2 flex items-center text-sm text-gray-500 sm:mt-0">
                        <p>생성일: {formatDate(gen.created_at)}</p>
                      </div>
                    </div>
                  </div>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
