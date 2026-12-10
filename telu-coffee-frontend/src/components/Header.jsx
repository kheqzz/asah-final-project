import React from 'react';
import { Coffee, RotateCcw } from 'lucide-react';

export default function Header({ activeTab, setActiveTab, activeBaristaCount, onReset }) {
  const tabs = [
    { id: 'kasir', label: 'Kasir' },
    { id: 'barista', label: 'Antrean', badge: activeBaristaCount },
    { id: 'stok', label: 'Data Stok' },
    { id: 'forecast', label: 'Prediksi AI' },
  ];

  return (
    <header className="bg-gradient-to-b from-[#231710] to-[#2C1E16] text-white shadow-lg sticky top-0 z-30 border-b border-white/10">
      <div className="max-w-7xl mx-auto px-5 pt-4 pb-1.5 flex justify-between items-center text-[11px] text-amber-100/75 font-medium">
        <span>Tel-U Coffee POS v1.0</span>
        <div className="flex items-center gap-2">
          <span className="inline-block w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
          <span>Real-Time Sync Aktif</span>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 pt-2 pb-4 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-3.5">
            <div className="w-11 h-11 rounded-2xl bg-gradient-to-br from-[#D98A54] to-[#A85D2F] flex items-center justify-center shadow-md border border-white/20 shrink-0">
              <Coffee className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="font-extrabold text-base sm:text-lg tracking-tight leading-tight text-white">
                Tel-U Coffee Purwokerto
              </h1>
              <p className="text-[11px] sm:text-xs text-amber-200/80 font-medium mt-0.5">
                Smart POS & Real-Time Inventory
              </p>
            </div>
          </div>

          <button
            onClick={onReset}
            className="lg:hidden flex items-center gap-1 text-[11px] px-2.5 py-1.5 rounded-xl bg-white/10 hover:bg-white/20 border border-white/10 text-amber-100 font-semibold transition"
          >
            <RotateCcw className="w-3.5 h-3.5" /> Reset
          </button>
        </div>

        <nav className="grid grid-cols-4 lg:flex bg-black/25 p-1 rounded-xl gap-1 border border-white/10">
          {tabs.map((tab) => {
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`py-2 px-1.5 lg:px-4 rounded-lg text-[11px] sm:text-xs text-center transition flex items-center justify-center gap-1.5 ${
                  isActive
                    ? 'bg-[#C87D4B] text-white font-bold shadow-sm'
                    : 'text-amber-100/90 hover:bg-white/10 font-semibold'
                }`}
              >
                <span>{tab.label}</span>
                {tab.badge > 0 && (
                  <span className="px-1.5 py-0.2 bg-white/20 text-white rounded-full text-[10px] font-bold">
                    {tab.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="hidden lg:flex items-center gap-3">
          <span className="text-xs bg-emerald-500/20 text-emerald-300 border border-emerald-400/30 px-3 py-1.5 rounded-full font-medium">
            ● Kasir Shift Pagi
          </span>
          <button
            onClick={onReset}
            className="flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-lg bg-white/10 hover:bg-white/20 text-amber-100 font-medium transition"
          >
            <RotateCcw className="w-3.5 h-3.5" /> Reset Demo
          </button>
        </div>
      </div>
    </header>
  );
}