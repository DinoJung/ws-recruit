'use client';

import { use, useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useGeneration } from '@/hooks/useGeneration';
import Link from 'next/link';

export default function GenerationResultPage(props: { params: Promise<{ id: string }> }) {
  const params = use(props.params);
  const router = useRouter();
  
  const { generation, isPolling, createGeneration } = useGeneration(params.id);
  
  const [copied, setCopied] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [editText, setEditText] = useState('');
  const [showInfo, setShowInfo] = useState(false);
  const [isRegenerating, setIsRegenerating] = useState(false);

  useEffect(() => {
    if (generation?.result_text && !isEditing) {
      setEditText(generation.result_text);
    }
  }, [generation?.result_text, isEditing]);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(editText || generation?.result_text || '');
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy', err);
    }
  };

  const handleRegenerate = async () => {
    if (!generation) return;
    setIsRegenerating(true);
    try {
      const payload = {
        job_posting_id: generation.job_posting_id,
        question_type: generation.question_type,
        template_variant: generation.template_variant || 'default',
        tone: generation.tone,
        char_limit: generation.char_limit,
        // Since we don't have exactly which were selected if not in pipeline_metadata, we just omit to let backend auto-select
      };
      const result = await createGeneration(payload);
      if (result?.id) {
        router.push(`/generate/${result.id}`);
      }
    } catch (err) {
      console.error('Regeneration failed', err);
      alert('다시 생성 중 오류가 발생했습니다.');
    } finally {
      setIsRegenerating(false);
    }
  };

  if (!generation) {
    return (
      <div className="max-w-4xl mx-auto py-12 flex justify-center">
        <svg className="animate-spin h-8 w-8 text-indigo-600" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
        </svg>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto py-8 space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <Link href="/generate" className="text-gray-500 hover:text-gray-700">
            &larr; 돌아가기
          </Link>
          <h1 className="text-2xl font-bold text-gray-900">자소서 생성 결과</h1>
        </div>
      </div>

      {(isPolling || generation.status === 'pending' || generation.status === 'processing') && (
        <div className="bg-white rounded-lg shadow p-12 flex flex-col items-center justify-center space-y-4">
          <svg className="animate-spin h-10 w-10 text-indigo-600" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
          </svg>
          <p className="text-gray-600 text-lg">AI가 자소서를 작성하고 있습니다...</p>
        </div>
      )}

      {generation.status === 'failed' && (
        <div className="bg-red-50 border-l-4 border-red-500 p-6 rounded-md">
          <h3 className="text-lg font-medium text-red-800">생성 실패</h3>
          <p className="mt-2 text-red-700">
            {generation.pipeline_metadata?.error || '자소서 생성 중 오류가 발생했습니다. 다시 시도해주세요.'}
          </p>
          <div className="mt-4">
            <button
              onClick={handleRegenerate}
              className="px-4 py-2 bg-red-100 text-red-800 hover:bg-red-200 rounded-md font-medium text-sm"
            >
              다시 생성
            </button>
          </div>
        </div>
      )}

      {generation.status === 'completed' && (
        <div className="space-y-6">
          <div className="bg-white rounded-lg shadow">
            <div className="px-6 py-4 border-b border-gray-200 flex justify-between items-center">
              <div className="flex items-center space-x-2">
                <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                  {generation.question_type}
                </span>
                <span className="text-sm text-gray-500">
                  총 {editText.length}자 (목표: {generation.char_limit}자)
                </span>
              </div>
              <div className="flex space-x-3">
                <button
                  onClick={() => setIsEditing(!isEditing)}
                  className="text-sm px-3 py-1.5 border border-gray-300 rounded-md text-gray-700 hover:bg-gray-50"
                >
                  {isEditing ? '수정 완료' : '수정하기'}
                </button>
                <button
                  onClick={handleCopy}
                  className={`text-sm px-3 py-1.5 border rounded-md font-medium flex items-center space-x-1 ${
                    copied 
                      ? 'border-green-500 text-green-700 bg-green-50' 
                      : 'border-indigo-600 text-indigo-600 hover:bg-indigo-50'
                  }`}
                >
                  {copied ? '복사됨! ✓' : '복사하기'}
                </button>
              </div>
            </div>
            
            <div className="p-6">
              {isEditing ? (
                <textarea
                  value={editText}
                  onChange={(e) => setEditText(e.target.value)}
                  className="w-full min-h-[400px] p-4 text-base text-gray-900 border border-indigo-500 rounded-md focus:ring-2 focus:ring-indigo-500 focus:outline-none"
                  style={{ lineHeight: 1.7 }}
                />
              ) : (
                <div 
                  className="whitespace-pre-wrap text-[16px] text-gray-900"
                  style={{ lineHeight: 1.7 }}
                >
                  {editText}
                </div>
              )}
            </div>
          </div>

          <div className="bg-gray-50 rounded-lg border border-gray-200 overflow-hidden">
            <button
              onClick={() => setShowInfo(!showInfo)}
              className="w-full px-6 py-4 flex justify-between items-center bg-gray-100 hover:bg-gray-200 focus:outline-none"
            >
              <span className="font-medium text-gray-700">생성 정보</span>
              <svg 
                className={`w-5 h-5 text-gray-500 transform transition-transform ${showInfo ? 'rotate-180' : ''}`} 
                fill="none" viewBox="0 0 24 24" stroke="currentColor"
              >
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
              </svg>
            </button>
            
            {showInfo && (
              <div className="p-6 space-y-4 text-sm text-gray-600 bg-white">
                <div>
                  <span className="font-medium text-gray-900">템플릿: </span>
                  {generation.pipeline_metadata?.template_id || generation.template_variant || '기본 템플릿'}
                </div>
                {generation.pipeline_metadata?.experiences_used && (
                  <div>
                    <span className="font-medium text-gray-900">사용된 경험: </span>
                    <ul className="list-disc list-inside ml-4 mt-1">
                      {generation.pipeline_metadata.experiences_used.map((exp, idx) => (
                        <li key={idx}>{exp}</li>
                      ))}
                    </ul>
                  </div>
                )}
                <div>
                  <span className="font-medium text-gray-900">생성 소요시간: </span>
                  {generation.pipeline_metadata?.total_timing_ms 
                    ? `${(generation.pipeline_metadata.total_timing_ms / 1000).toFixed(1)}초` 
                    : '알 수 없음'}
                </div>
              </div>
            )}
          </div>

          <div className="flex justify-center pt-4">
            <button
              onClick={handleRegenerate}
              disabled={isRegenerating}
              className="px-6 py-3 border border-transparent text-base font-medium rounded-md text-white bg-gray-800 hover:bg-gray-900 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-gray-900 disabled:opacity-50"
            >
              {isRegenerating ? '다시 생성 중...' : '다시 생성'}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
