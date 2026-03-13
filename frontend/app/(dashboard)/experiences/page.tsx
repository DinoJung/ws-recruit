'use client';

import Link from 'next/link';
import { useExperiences } from '../../../hooks/useExperiences';
import { useState } from 'react';
import type { Experience } from '../../../types/api';

function CompletionStatus({ experience }: { experience: Experience }) {
  const three_c = experience.three_c || {};
  const four_p = experience.four_p || {};

  const fields = [
    { name: 'Customer', filled: !!three_c.customer },
    { name: 'Company', filled: !!three_c.company },
    { name: 'Competitor', filled: !!three_c.competitor },
    { name: 'Product', filled: !!four_p.product },
    { name: 'Price', filled: !!four_p.price },
    { name: 'Place', filled: !!four_p.place },
    { name: 'Promotion', filled: !!four_p.promotion },
  ];

  const filledCount = fields.filter((f) => f.filled).length;

  return (
    <div className="mt-4">
      <div className="flex items-center space-x-2 text-sm text-gray-500 mb-2">
        <span>3C4P 작성 상태: {filledCount}/7</span>
      </div>
      <div className="flex flex-wrap gap-1">
        {fields.map((field) => (
          <span
            key={field.name}
            title={field.name}
            className={`inline-flex items-center justify-center px-2 py-1 text-xs font-medium rounded-full ${
              field.filled ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-400'
            }`}
          >
            {field.name.slice(0, 3)}
            {field.filled ? '✓' : ''}
          </span>
        ))}
      </div>
    </div>
  );
}

export default function ExperiencesPage() {
  const { experiences, isLoading, error, remove } = useExperiences();
  const [deleteId, setDeleteId] = useState<string | null>(null);

  if (error) {
    return <div className="text-red-500">경험 데이터를 불러오는데 실패했습니다.</div>;
  }

  const handleDelete = async () => {
    if (!deleteId) return;
    try {
      await remove(deleteId);
      setDeleteId(null);
    } catch (err) {
      console.error('Failed to delete experience', err);
      alert('삭제 중 오류가 발생했습니다.');
    }
  };

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-2xl font-bold text-gray-900">경험 관리</h2>
        <Link
          href="/experiences/new"
          className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-md font-medium"
        >
          새 경험 추가
        </Link>
      </div>

      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[1, 2, 3].map((n) => (
            <div key={n} className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 animate-pulse">
              <div className="h-6 bg-gray-200 rounded w-3/4 mb-4"></div>
              <div className="flex gap-2 mb-4">
                <div className="h-5 bg-gray-200 rounded w-16"></div>
                <div className="h-5 bg-gray-200 rounded w-16"></div>
              </div>
              <div className="h-4 bg-gray-200 rounded w-full mb-2"></div>
              <div className="h-4 bg-gray-200 rounded w-5/6"></div>
            </div>
          ))}
        </div>
      ) : !experiences || experiences.length === 0 ? (
        <div className="text-center py-12 bg-white rounded-lg shadow-sm border border-gray-200 text-gray-500">
          등록된 경험이 없습니다. 첫 번째 경험을 추가해보세요!
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {experiences.map((exp) => (
            <div key={exp.id} className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 flex flex-col justify-between hover:shadow-md transition-shadow">
              <div>
                <h3 className="text-lg font-bold text-gray-900 mb-2 line-clamp-2">{exp.title}</h3>
                {exp.tags && exp.tags.length > 0 && (
                  <div className="flex flex-wrap gap-2 mb-3">
                    {exp.tags.map((tag) => (
                      <span key={tag} className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                        {tag}
                      </span>
                    ))}
                  </div>
                )}
                {exp.description && (
                  <p className="text-sm text-gray-600 line-clamp-2">{exp.description}</p>
                )}
                <CompletionStatus experience={exp} />
              </div>
              <div className="mt-6 flex justify-end space-x-3 pt-4 border-t border-gray-100">
                <Link
                  href={`/experiences/${exp.id}/edit`}
                  className="text-sm text-blue-600 hover:text-blue-800 font-medium"
                >
                  수정
                </Link>
                <button
                  onClick={() => setDeleteId(exp.id)}
                  className="text-sm text-red-600 hover:text-red-800 font-medium"
                >
                  삭제
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {deleteId && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-lg p-6 max-w-sm w-full shadow-xl">
            <h3 className="text-lg font-bold text-gray-900 mb-2">경험 삭제</h3>
            <p className="text-gray-500 mb-6">
              정말 삭제하시겠습니까? 이 작업은 되돌릴 수 없습니다.
            </p>
            <div className="flex justify-end space-x-3">
              <button
                onClick={() => setDeleteId(null)}
                className="px-4 py-2 text-sm font-medium text-gray-700 bg-gray-100 hover:bg-gray-200 rounded-md"
              >
                취소
              </button>
              <button
                onClick={handleDelete}
                className="px-4 py-2 text-sm font-medium text-white bg-red-600 hover:bg-red-700 rounded-md"
              >
                삭제
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
