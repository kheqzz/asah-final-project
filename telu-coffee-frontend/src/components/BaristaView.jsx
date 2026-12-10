import React from 'react';
import { CheckCircle2 } from 'lucide-react';

export default function BaristaView({ queue, onAdvanceOrder }) {
  return (
    <section className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 py-5">
      <div className="mb-4">
        <h2 className="font-bold text-lg text-[#2C1E16]">Antrean Pesanan Barista (Real-Time)</h2>
        <p className="text-xs text-gray-500">Pesanan otomatis masuk ke layar bar setelah kasir menyelesaikan transaksi</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {queue.map((order, idx) => {
          const badgeStyle =
            order.status === 'Menunggu'
              ? 'bg-amber-100 text-amber-800'
              : order.status === 'Sedang Diracik'
              ? 'bg-blue-100 text-blue-700'
              : 'bg-emerald-100 text-emerald-700';

          return (
            <div
              key={order.id}
              className="bg-white rounded-2xl border border-[#E6E0D6] p-4 shadow-2xs flex flex-col justify-between"
            >
              <div>
                <div className="flex justify-between items-center pb-2.5 border-b border-[#E6E0D6]">
                  <div>
                    <span className="font-bold text-sm text-[#2C1E16]">#{order.id}</span>
                    <span className="text-[11px] text-gray-400 ml-1.5">
                      • {order.time} ({order.method})
                    </span>
                  </div>
                  <span className={`text-[10px] font-bold px-2.5 py-0.5 rounded-full ${badgeStyle}`}>
                    {order.status}
                  </span>
                </div>

                <div className="py-2.5 divide-y divide-stone-100">
                  {order.items.map((it, i) => (
                    <div key={i} className="flex justify-between text-xs py-1.5">
                      <span className="font-semibold text-[#2C1E16]">
                        {it.qty}x {it.name}
                      </span>
                      <span className="text-gray-400">{it.note}</span>
                    </div>
                  ))}
                </div>
              </div>

              {order.status !== 'Selesai' ? (
                <button
                  onClick={() => onAdvanceOrder(idx)}
                  className={`w-full py-2.5 rounded-xl text-white text-xs font-bold mt-2 flex items-center justify-center gap-1.5 transition ${
                    order.status === 'Menunggu' ? 'bg-[#2C1E16]' : 'bg-emerald-600'
                  }`}
                >
                  <CheckCircle2 className="w-4 h-4" />
                  {order.status === 'Menunggu' ? 'Mulai Racik Minuman' : 'Tandai Pesanan Siap'}
                </button>
              ) : (
                <div className="text-center text-[11px] font-semibold text-emerald-700 py-2 bg-emerald-50 rounded-xl mt-2">
                  Pesanan Selesai Disajikan
                </div>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}