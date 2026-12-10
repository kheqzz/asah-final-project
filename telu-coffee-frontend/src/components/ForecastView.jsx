import React from 'react';
import { Sparkles } from 'lucide-react';

export default function ForecastView({ forecast }) {
  const maxVal = Math.max(...forecast.series.map((s) => s.value), 8);

  return (
    <section className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 py-5">
      <div className="mb-4">
        <h2 className="font-bold text-lg text-[#2C1E16]">Prediksi Kebutuhan Stok (Basic AI Forecasting)</h2>
        <p className="text-xs text-gray-500">Analisis pola konsumsi historis untuk mencegah pembatalan pesanan</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-7 bg-white p-5 rounded-2xl border border-[#E6E0D6] shadow-sm flex flex-col justify-between">
          <div className="flex flex-wrap justify-between items-start gap-2">
            <div>
              <h3 className="font-bold text-base text-[#2C1E16]">{forecast.chartTitle}</h3>
              <p className="text-xs text-gray-500">{forecast.chartSubtitle}</p>
            </div>
            <div className="flex items-center gap-3 text-[11px] font-semibold">
              <span className="flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-xs bg-[#2C1E16] inline-block" /> Historis
              </span>
              <span className="flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-xs bg-[#C87D4B] inline-block" /> Prediksi AI
              </span>
            </div>
          </div>

          <div className="mt-6">
            <div className="h-44 flex items-end justify-between gap-2.5 sm:gap-4 pt-6 px-2 border-b border-[#E6E0D6]">
              {forecast.series.map((item) => {
                const heightPct = Math.round((item.value / maxVal) * 100);
                const isPred = item.type === 'predicted';
                return (
                  <div key={item.day} className="flex-1 flex flex-col items-center h-full justify-end">
                    <span
                      className={`text-[10px] mb-1 ${
                        isPred ? 'font-bold text-[#C87D4B]' : 'font-semibold text-gray-500'
                      }`}
                    >
                      {item.value}L{isPred ? '*' : ''}
                    </span>
                    <div
                      style={{ height: `${heightPct}%` }}
                      className={`w-full rounded-t-lg transition-all ${
                        isPred
                          ? 'bg-amber-100 border-2 border-dashed border-[#C87D4B]'
                          : 'bg-[#2C1E16]'
                      }`}
                    />
                  </div>
                );
              })}
            </div>
            <div className="flex justify-between text-[11px] text-gray-500 mt-2.5 px-2">
              {forecast.series.map((item) => (
                <span
                  key={item.day}
                  className={`flex-1 text-center ${
                    item.type === 'predicted' ? 'font-bold text-[#C87D4B]' : ''
                  }`}
                >
                  {item.day}
                </span>
              ))}
            </div>
          </div>
        </div>

        <div className="lg:col-span-5 bg-white p-5 rounded-2xl border border-amber-300 shadow-sm space-y-3.5">
          <div className="flex items-center gap-2">
            <span className="w-7 h-7 rounded-lg bg-amber-100 text-amber-700 flex items-center justify-center">
              <Sparkles className="w-4 h-4" />
            </span>
            <h3 className="font-bold text-base text-[#2C1E16]">Rekomendasi Belanja Cerdas</h3>
          </div>

          {forecast.recommendations.map((rec) => {
            const styleMap = {
              HIGH: { card: 'bg-red-50/80 border-red-200', title: 'text-red-800', badge: 'bg-red-600' },
              MEDIUM: { card: 'bg-amber-50/80 border-amber-200', title: 'text-amber-900', badge: 'bg-amber-500' },
              SAFE: { card: 'bg-emerald-50/70 border-emerald-200', title: 'text-emerald-900', badge: 'bg-emerald-600' },
            }[rec.priority];

            return (
              <div key={rec.id} className={`p-3.5 rounded-xl border ${styleMap.card}`}>
                <div className="flex justify-between items-center mb-1">
                  <span className={`font-bold text-xs ${styleMap.title}`}>{rec.ingredientName}</span>
                  <span className={`text-[10px] font-extrabold px-2 py-0.5 rounded-full text-white ${styleMap.badge}`}>
                    {rec.badge}
                  </span>
                </div>
                <p className="text-xs text-gray-700 leading-relaxed">
                  {rec.message} <strong>{rec.actionText}</strong>.
                </p>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}