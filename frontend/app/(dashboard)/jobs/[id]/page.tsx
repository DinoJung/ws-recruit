'use client';

import { useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { useJobs } from '@/hooks/useJobs';
import Link from 'next/link';

export default function JobDetailPage() {
  const params = useParams();
  const id = params?.id as string;
  const router = useRouter();
  
  const { job, isLoading, error, remove } = useJobs(id);
  const [isRawTextExpanded, setIsRawTextExpanded] = useState(true);

  if (isLoading) return <div>로딩 중...</div>;
  if (error || !job) return <div className="text-red-500">채용공고를 불러오지 못했습니다.</div>;

  const handleDelete = async () => {
    if (confirm('정말로 이 채용공고를 삭제하시겠습니까?')) {
      try {
        await remove(job.id);
        router.push('/jobs');
      } catch (err) {
        console.error('Failed to delete', err);
        alert('삭제에 실패했습니다.');
      }
    }
  };

  const analyzed = job.analyzed_requirements as any;

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="flex justify-between items-start">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">{job.company_name}</h1>
          <h2 className="text-xl text-gray-600 mt-2">{job.position_title}</h2>
          {job.source_url && (
            <a 
              href={job.source_url} 
              target="_blank" 
              rel="noopener noreferrer"
              className="text-blue-600 hover:underline mt-2 inline-block text-sm"
            >
              원문 공고 보기 ↗
            </a>
          )}
        </div>
        <div className="flex space-x-3">
          <Link
            href={`/generate?job_id=${job.id}`}
            className="bg-blue-600 hover:bg-blue-700 text-white px-5 py-2 rounded-md font-medium shadow-sm"
          >
            자소서 생성하기
          </Link>
          <button
            onClick={handleDelete}
            className="border border-red-200 text-red-600 hover:bg-red-50 px-4 py-2 rounded-md font-medium"
          >
            삭제
          </button>
        </div>
      </div>

      <div className="bg-white rounded-lg shadow-sm border border-gray-100 overflow-hidden">
        <button
          onClick={() => setIsRawTextExpanded(!isRawTextExpanded)}
          className="w-full flex justify-between items-center p-6 bg-gray-50 hover:bg-gray-100 transition-colors"
        >
          <h3 className="text-lg font-semibold text-gray-900">채용공고 전문</h3>
          <span className="text-gray-500">
            {isRawTextExpanded ? '접기 ▲' : '펼치기 ▼'}
          </span>
        </button>
        {isRawTextExpanded && (
          <div className="p-6 border-t border-gray-100 whitespace-pre-wrap text-gray-700 font-mono text-sm leading-relaxed">
            {job.raw_text}
          </div>
        )}
      </div>

      <div className="bg-white rounded-lg shadow-sm border border-gray-100 p-6">
        <div className="flex items-center space-x-3 mb-6">
          <h3 className="text-lg font-semibold text-gray-900">분석된 요건</h3>
          {!analyzed && (
            <span className="bg-yellow-100 text-yellow-800 text-xs px-2 py-1 rounded-full font-medium">
              분석 전
            </span>
          )}
        </div>

        {analyzed ? (
          <div className="grid gap-6 md:grid-cols-2">
            {analyzed.position_level && (
              <div className="md:col-span-2">
                <h4 className="text-sm font-semibold text-gray-500 mb-2">포지션 레벨</h4>
                <p className="text-gray-900 bg-gray-50 p-3 rounded-md">{analyzed.position_level}</p>
              </div>
            )}
            
            <div>
              <h4 className="text-sm font-semibold text-gray-500 mb-2">주요 업무 (Key Responsibilities)</h4>
              <ul className="list-disc list-inside space-y-1 text-gray-700 bg-gray-50 p-4 rounded-md h-full">
                {analyzed.key_responsibilities?.map((item: string, i: number) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </div>

            <div>
              <h4 className="text-sm font-semibold text-gray-500 mb-2">자격 요건 (Required Skills)</h4>
              <ul className="list-disc list-inside space-y-1 text-gray-700 bg-gray-50 p-4 rounded-md h-full">
                {analyzed.required_skills?.map((item: string, i: number) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </div>

            <div>
              <h4 className="text-sm font-semibold text-gray-500 mb-2">우대 사항 (Preferred Qualifications)</h4>
              <ul className="list-disc list-inside space-y-1 text-gray-700 bg-gray-50 p-4 rounded-md h-full">
                {analyzed.preferred_qualifications?.map((item: string, i: number) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </div>

            <div>
              <h4 className="text-sm font-semibold text-gray-500 mb-2">기업 가치/문화 (Company Values)</h4>
              <ul className="list-disc list-inside space-y-1 text-gray-700 bg-gray-50 p-4 rounded-md h-full">
                {analyzed.company_values?.map((item: string, i: number) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </div>

            {analyzed.domain_keywords && analyzed.domain_keywords.length > 0 && (
              <div className="md:col-span-2">
                <h4 className="text-sm font-semibold text-gray-500 mb-2">도메인 키워드</h4>
                <div className="flex flex-wrap gap-2">
                  {analyzed.domain_keywords.map((kw: string, i: number) => (
                    <span key={i} className="bg-blue-50 text-blue-700 px-3 py-1 rounded-full text-sm">
                      {kw}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        ) : (
          <div className="text-gray-500 text-center py-8 bg-gray-50 rounded-md">
            <p>자기소개서 생성 시 AI가 공고를 분석하여 요건을 추출합니다.</p>
          </div>
        )}
      </div>
    </div>
  );
}
