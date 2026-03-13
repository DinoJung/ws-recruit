'use client';

import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useJobs } from '@/hooks/useJobs';
import { useRouter } from 'next/navigation';
import Link from 'next/link';

const jobSchema = z.object({
  company_name: z.string().min(1, '회사명을 입력해주세요'),
  position_title: z.string().min(1, '직무/포지션을 입력해주세요'),
  raw_text: z.string().min(50, '채용공고 내용을 50자 이상 입력해주세요'),
  source_url: z.string().url('유효한 URL을 입력해주세요').optional().or(z.literal('')),
});

type JobFormValues = z.infer<typeof jobSchema>;

export default function NewJobPage() {
  const router = useRouter();
  const { create } = useJobs();

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<JobFormValues>({
    resolver: zodResolver(jobSchema),
    defaultValues: {
      company_name: '',
      position_title: '',
      raw_text: '',
      source_url: '',
    },
  });

  const rawText = watch('raw_text');

  const onSubmit = async (data: JobFormValues) => {
    try {
      const payload = {
        ...data,
        source_url: data.source_url || undefined,
      };
      await create(payload);
      router.push('/jobs');
    } catch (err) {
      console.error('Failed to create job posting', err);
      alert('저장에 실패했습니다.');
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">새 공고 입력</h1>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6 bg-white p-6 rounded-lg shadow">
        <div className="grid gap-6 md:grid-cols-2">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              회사명
            </label>
            <input
              type="text"
              {...register('company_name')}
              className="w-full rounded-md border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="예: 토스"
            />
            {errors.company_name && (
              <p className="mt-1 text-sm text-red-500">{errors.company_name.message}</p>
            )}
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              직무/포지션
            </label>
            <input
              type="text"
              {...register('position_title')}
              className="w-full rounded-md border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="예: 프론트엔드 엔지니어"
            />
            {errors.position_title && (
              <p className="mt-1 text-sm text-red-500">{errors.position_title.message}</p>
            )}
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            채용공고 전문
          </label>
          <textarea
            {...register('raw_text')}
            className="w-full min-h-[200px] rounded-md border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
            placeholder="채용공고의 담당업무, 자격요건, 우대사항 등을 붙여넣기 해주세요"
          />
          <div className="mt-1 flex justify-between items-center text-sm">
            {errors.raw_text ? (
              <span className="text-red-500">{errors.raw_text.message}</span>
            ) : (
              <span />
            )}
            <span className={rawText.length < 50 ? 'text-red-500 font-medium' : 'text-gray-500'}>
              {rawText.length}자
            </span>
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            공고 URL (선택사항)
          </label>
          <input
            type="text"
            {...register('source_url')}
            className="w-full rounded-md border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
            placeholder="https://"
          />
          {errors.source_url && (
            <p className="mt-1 text-sm text-red-500">{errors.source_url.message}</p>
          )}
        </div>

        <div className="flex justify-end space-x-4 pt-4 border-t border-gray-100">
          <Link
            href="/jobs"
            className="px-4 py-2 text-sm font-medium text-gray-700 bg-gray-100 hover:bg-gray-200 rounded-md"
          >
            취소
          </Link>
          <button
            type="submit"
            disabled={isSubmitting}
            className="px-4 py-2 text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 rounded-md disabled:bg-blue-400"
          >
            {isSubmitting ? '저장 중...' : '저장'}
          </button>
        </div>
      </form>
    </div>
  );
}
