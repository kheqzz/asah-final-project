import React from 'react';
import { Plus } from 'lucide-react';

export default function StokView({ ingredients, onRestock }) {
  const lowCount = ingredients.filter((i) => i.stock > 0 && i.stock <= i.min).length;
  const outCount = ingredients.filter((i) => i.stock === 0).length;
  const safeCount = ingredients.length - lowCount - outCount;

  return (
    <section className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 py-5">
      <div className="flex flex-wrap justify-between items-center gap-3 mb-4">
        <div>
          <h2 className="font-bold text-lg text-[#2C1E16]">Dasbor Pemantauan Stok Bahan Baku</h2>
          <p className="text-xs text-gray-500">Pemotongan otomatis (Auto-Deduct) berdasarkan takaran resep</p>
        </div>
        <span className="text-xs font-semibold px-3 py-1.5 rounded-lg bg-amber-100 text-amber-800 border border-amber-200">
          Sinkronisasi Real-Time Aktif
        </span>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 mb-5">
        <div className="bg-white p-4 rounded-2xl border border-[#E6E0D6]">
          <p className="text-xs text-gray-500">Total Bahan Baku</p>
          <p className="text-xl font-extrabold text-[#2C1E16] mt-1">{ingredients.length} Item</p>
        </div>
        <div className="bg-emerald-50/70 p-4 rounded-2xl border border-emerald-200">
          <p className="text-xs text-emerald-700 font-medium">Status Aman</p>
          <p className="text-xl font-extrabold text-emerald-700 mt-1">{safeCount} Item</p>
        </div>
        <div className="bg-amber-50/80 p-4 rounded-2xl border border-amber-200">
          <p className="text-xs text-amber-700 font-medium">Stok Menipis</p>
          <p className="text-xl font-extrabold text-amber-700 mt-1">{lowCount} Item</p>
        </div>
        <div className="bg-red-50/80 p-4 rounded-2xl border border-red-200">
          <p className="text-xs text-red-700 font-medium">Habis (Terkunci)</p>
          <p className="text-xl font-extrabold text-red-700 mt-1">{outCount} Item</p>
        </div>
      </div>

      <div className="bg-white rounded-2xl border border-[#E6E0D6] shadow-sm overflow-x-auto">
        <table className="w-full text-left text-sm min-w-[540px]">
          <thead className="bg-stone-100/80 text-[11px] uppercase tracking-wider text-gray-600 border-b border-[#E6E0D6]">
            <tr>
              <th className="p-3.5">Nama Bahan Baku</th>
              <th className="p-3.5">Sisa Stok</th>
              <th className="p-3.5">Level</th>
              <th className="p-3.5">Status</th>
              <th className="p-3.5 text-right">Aksi</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#E6E0D6]">
            {ingredients.map((ing) => {
              const pct = Math.min(100, Math.round((ing.stock / ing.max) * 100));
              const isOut = ing.stock === 0;
              const isLow = ing.stock > 0 && ing.stock <= ing.min;

              return (
                <tr key={ing.id}>
                  <td className="p-3.5 font-bold text-[#2C1E16]">{ing.name}</td>
                  <td
                    className={`p-3.5 font-bold ${
                      isOut ? 'text-red-600' : isLow ? 'text-amber-700' : 'text-[#2C1E16]'
                    }`}
                  >
                    {ing.stock.toLocaleString('id-ID')} {ing.unit}
                  </td>
                  <td className="p-3.5 w-36">
                    <div className="w-full bg-gray-200 h-2 rounded-full overflow-hidden">
                      <div
                        className={`h-2 rounded-full transition-all ${
                          isOut ? 'bg-red-500' : isLow ? 'bg-amber-500' : 'bg-emerald-500'
                        }`}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </td>
                  <td className="p-3.5">
                    <span
                      className={`text-[11px] font-bold px-2.5 py-1 rounded-full ${
                        isOut
                          ? 'bg-red-100 text-red-700'
                          : isLow
                          ? 'bg-amber-100 text-amber-800'
                          : 'bg-emerald-100 text-emerald-700'
                      }`}
                    >
                      {isOut ? 'Habis' : isLow ? 'Menipis' : 'Aman'}
                    </span>
                  </td>
                  <td className="p-3.5 text-right">
                    <button
                      onClick={() => onRestock(ing.id, 1000)}
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-[#C87D4B] text-[#C87D4B] hover:bg-amber-50 text-xs font-bold transition"
                    >
                      <Plus className="w-3.5 h-3.5" /> Restock 1.000
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}