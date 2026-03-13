'use client';

import { useState, useEffect, Suspense } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useJobs } from '@/hooks/useJobs';
import { useExperiences } from '@/hooks/useExperiences';
import { useGeneration } from '@/hooks/useGeneration';
import Link from 'next/link';

function GenerateWizard() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const initialJobId = searchParams.get('job_id') || '';

  const { jobs } = useJobs();
  const { experiences } = useExperiences();
  const { createGeneration } = useGeneration();

  const [jobId, setJobId] = useState(initialJobId);
  const [questionType, setQuestionType] = useState('지원동기');
  const [tone, setTone] = useState('balanced');
  const [charLimit, setCharLimit] = useState<number>(800);
  const [autoSelectExperiences, setAutoSelectExperiences] = useState(true);
  const [selectedExperienceIds, setSelectedExperienceIds] = useState<string[]>([]);
  
  const [isGenerating, setIsGenerating] = useState(false);
  const [progressMessage, setProgressMessage] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  const handleExperienceToggle = (id: string) => {
    setSelectedExperienceIds(prev => 
      prev.includes(id) ? prev.filter(e => e !== id) : [...prev, id]
    );
  };

  const handleGenerate = async () => {
    if (!jobId) {
      setErrorMsg('채용공고를 선택해주세요.');
      return;
    }
    if (!autoSelectExperiences && selectedExperienceIds.length === 0) {
      setErrorMsg('최소 1개의 경험을 선택하거나 자동 선택을 활성화해주세요.');
      return;
    }

    setErrorMsg('');
    setIsGenerating(true);
    setProgressMessage('채용공고 분석 중...');

    // Simulate progress
    const timer1 = setTimeout(() => setProgressMessage('경험 매칭 중...'), 1000);
    const timer2 = setTimeout(() => setProgressMessage('자소서 작성 중...'), 3000);

    try {
      const payload = {
        job_posting_id: jobId,
        question_type: questionType,
        template_variant: 'default',
        tone,
        char_limit: charLimit,
        selected_experience_ids: autoSelectExperiences ? undefined : selectedExperienceIds,
      };

      const result = await createGeneration(payload);
      clearTimeout(timer1);
      clearTimeout(timer2);
      
      if (result && result.id) {
        router.push(`/generate/${result.id}`);
      } else {
        throw new Error('응답에 생성 ID가 없습니다.');
      }
    } catch (err: any) {
      clearTimeout(timer1);
      clearTimeout(timer2);
      setIsGenerating(false);
      setProgressMessage('');
      setErrorMsg(err?.response?.data?.detail || err.message || '생성 중 오류가 발생했습니다.');
    }
  };

  return (
    <div className="max-w-3xl mx-auto py-8">
      <div className="flex justify-between items-center mb-8">
        <h1 className="text-2xl font-bold text-gray-900">새 자소서 생성</h1>
        <Link href="/generate/history" className="text-indigo-600 hover:text-indigo-800">
          생성 내역 보기
        </Link>
      </div>

      <div className="bg-white rounded-lg shadow p-6 space-y-8">
        {/* Step 1: Select Job */}
        <section>
          <h2 className="text-lg font-medium text-gray-900 mb-4">1. 채용공고 선택</h2>
          <select
            value={jobId}
            onChange={(e) => setJobId(e.target.value)}
            className="mt-1 block w-full pl-3 pr-10 py-2 text-base border-gray-300 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm rounded-md border"
            disabled={isGenerating}
          >
            <option value="">공고를 선택해주세요</option>
            {jobs?.map((job) => (
              <option key={job.id} value={job.id}>
                {job.company_name} - {job.position_title}
              </option>
            ))}
          </select>
        </section>

        {/* Step 2: Configuration */}
        <section>
          <h2 className="text-lg font-medium text-gray-900 mb-4">2. 작성 설정</h2>
          
          <div className="space-y-6">
            {/* Question Type */}
            <div>
              <label className="text-sm font-medium text-gray-700">질문 유형</label>
              <div className="mt-2 flex gap-4">
                {['지원동기', '직무역량', '팀워크'].map((type) => (
                  <label key={type} className="flex items-center">
                    <input
                      type="radio"
                      name="questionType"
                      value={type}
                      checked={questionType === type}
                      onChange={(e) => setQuestionType(e.target.value)}
                      className="focus:ring-indigo-500 h-4 w-4 text-indigo-600 border-gray-300"
                      disabled={isGenerating}
                    />
                    <span className="ml-2 text-sm text-gray-700">{type}</span>
                  </label>
                ))}
              </div>
            </div>

            {/* Tone */}
            <div>
              <label className="text-sm font-medium text-gray-700">어조</label>
              <div className="mt-2 flex gap-4 flex-wrap">
                {[
                  { value: 'formal', label: '합쇼체 (대기업/공기업)' },
                  { value: 'balanced', label: '일반 (대부분의 기업)' },
                  { value: 'semi-formal', label: '해요체 (스타트업/IT기업)' },
                ].map((t) => (
                  <label key={t.value} className="flex items-center">
                    <input
                      type="radio"
                      name="tone"
                      value={t.value}
                      checked={tone === t.value}
                      onChange={(e) => setTone(e.target.value)}
                      className="focus:ring-indigo-500 h-4 w-4 text-indigo-600 border-gray-300"
                      disabled={isGenerating}
                    />
                    <span className="ml-2 text-sm text-gray-700">{t.label}</span>
                  </label>
                ))}
              </div>
            </div>

            {/* Character Limit */}
            <div>
              <label className="text-sm font-medium text-gray-700">글자 수</label>
              <div className="mt-2 flex shadow-sm rounded-md w-fit">
                {[500, 800, 1000, 1500].map((limit, idx) => (
                  <button
                    key={limit}
                    type="button"
                    onClick={() => setCharLimit(limit)}
                    disabled={isGenerating}
                    className={`relative inline-flex items-center px-4 py-2 text-sm font-medium border ${
                      idx === 0 ? 'rounded-l-md' : idx === 3 ? 'rounded-r-md' : '-ml-px'
                    } ${
                      charLimit === limit
                        ? 'z-10 bg-indigo-50 border-indigo-500 text-indigo-600'
                        : 'bg-white border-gray-300 text-gray-700 hover:bg-gray-50'
                    }`}
                  >
                    {limit}자
                  </button>
                ))}
              </div>
            </div>

            {/* Experience Selection */}
            <div>
              <label className="text-sm font-medium text-gray-700 flex items-center justify-between">
                <span>경험 선택</span>
                <label className="flex items-center font-normal">
                  <input
                    type="checkbox"
                    checked={autoSelectExperiences}
                    onChange={(e) => setAutoSelectExperiences(e.target.checked)}
                    className="focus:ring-indigo-500 h-4 w-4 text-indigo-600 border-gray-300 rounded mr-2"
                    disabled={isGenerating}
                  />
                  자동 선택 (상위 3개)
                </label>
              </label>
              
              {!autoSelectExperiences && (
                <div className="mt-3 border rounded-md border-gray-200 p-4 max-h-60 overflow-y-auto space-y-2">
                  {experiences?.length === 0 ? (
                    <p className="text-sm text-gray-500">등록된 경험이 없습니다.</p>
                  ) : (
                    experiences?.map(exp => (
                      <label key={exp.id} className="flex items-start">
                        <input
                          type="checkbox"
                          checked={selectedExperienceIds.includes(exp.id)}
                          onChange={() => handleExperienceToggle(exp.id)}
                          className="mt-1 focus:ring-indigo-500 h-4 w-4 text-indigo-600 border-gray-300 rounded"
                          disabled={isGenerating}
                        />
                        <div className="ml-3">
                          <span className="block text-sm font-medium text-gray-700">{exp.title}</span>
                          {exp.tags && exp.tags.length > 0 && (
                            <span className="block text-xs text-gray-500 mt-1">
                              {exp.tags.join(', ')}
                            </span>
                          )}
                        </div>
                      </label>
                    ))
                  )}
                </div>
              )}
            </div>
          </div>
        </section>

        {/* Error Message */}
        {errorMsg && (
          <div className="p-4 bg-red-50 text-red-700 rounded-md text-sm">
            {errorMsg}
          </div>
        )}

        {/* Actions */}
        <div className="pt-4 flex justify-end">
          <button
            onClick={handleGenerate}
            disabled={isGenerating}
            className="px-6 py-3 border border-transparent text-base font-medium rounded-md shadow-sm text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 disabled:opacity-50 disabled:cursor-not-allowed flex items-center"
          >
            {isGenerating ? (
              <>
                <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                {progressMessage}
              </>
            ) : (
              '자소서 생성하기'
            )}
          </button>
        </div>
      </div>
    </div>
  );
}

export default function GeneratePage() {
  return (
    <Suspense fallback={<div className="p-8 text-center">Loading...</div>}>
      <GenerateWizard />
    </Suspense>
  );
}
