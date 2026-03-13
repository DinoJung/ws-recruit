'use client';

import { useState, useEffect, use } from 'react';
import { useRouter } from 'next/navigation';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import * as z from 'zod';
import { useExperience } from '../../../../../hooks/useExperiences';
import Link from 'next/link';

const experienceSchema = z.object({
  title: z.string().min(1, '경험 제목을 입력해주세요.'),
  description: z.string().optional(),
  three_c: z.object({
    customer: z.string().optional(),
    company: z.string().optional(),
    competitor: z.string().optional(),
  }).optional(),
  four_p: z.object({
    product: z.string().optional(),
    price: z.string().optional(),
    place: z.string().optional(),
    promotion: z.string().optional(),
  }).optional(),
  tags: z.string().optional(),
});

type ExperienceFormData = z.infer<typeof experienceSchema>;

export default function EditExperiencePage({ params }: { params: Promise<{ id: string }> }) {
  const router = useRouter();
  
  // Unwrap params in Next.js 15
  const resolvedParams = use(params);
  const { id } = resolvedParams;

  const { experience, isLoading, update } = useExperience(id);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const [is3CExpanded, setIs3CExpanded] = useState(true);
  const [is4PExpanded, setIs4PExpanded] = useState(true);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<ExperienceFormData>({
    resolver: zodResolver(experienceSchema),
    defaultValues: {
      three_c: { customer: '', company: '', competitor: '' },
      four_p: { product: '', price: '', place: '', promotion: '' },
      tags: '',
    },
  });

  useEffect(() => {
    if (experience) {
      reset({
        title: experience.title,
        description: experience.description || '',
        three_c: {
          customer: experience.three_c?.customer || '',
          company: experience.three_c?.company || '',
          competitor: experience.three_c?.competitor || '',
        },
        four_p: {
          product: experience.four_p?.product || '',
          price: experience.four_p?.price || '',
          place: experience.four_p?.place || '',
          promotion: experience.four_p?.promotion || '',
        },
        tags: experience.tags?.join(', ') || '',
      });
    }
  }, [experience, reset]);

  const onSubmit = async (data: ExperienceFormData) => {
    setIsSubmitting(true);
    try {
      const tagsArray = data.tags
        ? data.tags.split(',').map((t) => t.trim()).filter(Boolean)
        : [];

      await update({
        title: data.title,
        description: data.description,
        three_c: data.three_c,
        four_p: data.four_p,
        tags: tagsArray,
      });

      router.push('/experiences');
    } catch (err) {
      console.error('Failed to update experience', err);
      alert('수정 중 오류가 발생했습니다.');
    } finally {
      setIsSubmitting(false);
    }
  };

  if (isLoading) {
    return <div className="p-8 text-center text-gray-500">불러오는 중...</div>;
  }

  if (!experience) {
    return <div className="p-8 text-center text-red-500">경험을 찾을 수 없습니다.</div>;
  }

  return (
    <div className="max-w-3xl mx-auto py-6">
      <div className="mb-8">
        <h2 className="text-2xl font-bold text-gray-900">경험 수정</h2>
        <p className="text-gray-500 mt-1">기존 경험을 수정합니다.</p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6 bg-white p-8 rounded-lg shadow-sm border border-gray-200">
        <div>
          <label htmlFor="title" className="block text-sm font-medium text-gray-700 mb-1">
            경험 제목 <span className="text-red-500">*</span>
          </label>
          <input
            id="title"
            type="text"
            {...register('title')}
            className={`w-full p-2 border rounded-md focus:ring-blue-500 focus:border-blue-500 ${errors.title ? 'border-red-500' : 'border-gray-300'}`}
          />
          {errors.title && <p className="mt-1 text-sm text-red-600">{errors.title.message}</p>}
        </div>

        <div>
          <label htmlFor="description" className="block text-sm font-medium text-gray-700 mb-1">
            경험 설명
          </label>
          <textarea
            id="description"
            rows={3}
            {...register('description')}
            className="w-full p-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
          />
        </div>

        {/* 3C Section */}
        <div className="border border-gray-200 rounded-md overflow-hidden">
          <button
            type="button"
            onClick={() => setIs3CExpanded(!is3CExpanded)}
            className="w-full bg-gray-50 px-4 py-3 flex justify-between items-center text-left font-medium text-gray-900 focus:outline-none"
          >
            <span>3C 분석 (Why - 배경 및 도전과제)</span>
            <span>{is3CExpanded ? '▲' : '▼'}</span>
          </button>
          
          {is3CExpanded && (
            <div className="p-4 space-y-4 bg-white border-t border-gray-200">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Customer (고객/대상)</label>
                <textarea
                  {...register('three_c.customer')}
                  placeholder="예: 2030 MZ세대 타겟 고객, 학과 내 후배 개발자"
                  rows={2}
                  className="w-full p-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Company (도전과제)</label>
                <textarea
                  {...register('three_c.company')}
                  placeholder="예: 마케팅팀 분기 매출 목표 달성, 프로젝트 일정 지연 문제"
                  rows={2}
                  className="w-full p-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Competitor (벤치마크)</label>
                <textarea
                  {...register('three_c.competitor')}
                  placeholder="예: 경쟁사 A의 인플루언서 마케팅 성공 사례 분석"
                  rows={2}
                  className="w-full p-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                />
              </div>
            </div>
          )}
        </div>

        {/* 4P Section */}
        <div className="border border-gray-200 rounded-md overflow-hidden">
          <button
            type="button"
            onClick={() => setIs4PExpanded(!is4PExpanded)}
            className="w-full bg-gray-50 px-4 py-3 flex justify-between items-center text-left font-medium text-gray-900 focus:outline-none"
          >
            <span>4P 분석 (What & How - 실행 및 결과)</span>
            <span>{is4PExpanded ? '▲' : '▼'}</span>
          </button>
          
          {is4PExpanded && (
            <div className="p-4 space-y-4 bg-white border-t border-gray-200">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Product (결과/수치)</label>
                <textarea
                  {...register('four_p.product')}
                  placeholder="예: SNS 캠페인으로 ROI 200% 달성"
                  rows={2}
                  className="w-full p-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Price (인정받은 가치)</label>
                <textarea
                  {...register('four_p.price')}
                  placeholder="예: 고객 재구매율 35% 상승, 만족도 4.5/5"
                  rows={2}
                  className="w-full p-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Place (실행 방법/환경)</label>
                <textarea
                  {...register('four_p.place')}
                  placeholder="예: 인스타그램 + 유튜브 숏폼 콘텐츠"
                  rows={2}
                  className="w-full p-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Promotion (확산/반응)</label>
                <textarea
                  {...register('four_p.promotion')}
                  placeholder="예: 캠페인 영상 조회수 50만, 사내 우수 사례 공유"
                  rows={2}
                  className="w-full p-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
                />
              </div>
            </div>
          )}
        </div>

        <div>
          <label htmlFor="tags" className="block text-sm font-medium text-gray-700 mb-1">
            태그 (쉼표로 구분)
          </label>
          <input
            id="tags"
            type="text"
            {...register('tags')}
            placeholder="예: 리더십, 문제해결, 파이썬"
            className="w-full p-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500"
          />
        </div>

        <div className="flex justify-end space-x-4 pt-6 border-t border-gray-100">
          <Link
            href="/experiences"
            className="px-6 py-2 border border-gray-300 text-gray-700 rounded-md hover:bg-gray-50 font-medium"
          >
            취소
          </Link>
          <button
            type="submit"
            disabled={isSubmitting}
            className="px-6 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:bg-blue-400 font-medium"
          >
            {isSubmitting ? '저장 중...' : '저장'}
          </button>
        </div>
      </form>
    </div>
  );
}
