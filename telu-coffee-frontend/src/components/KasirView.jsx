import React, { useState } from 'react';
import { Search, Lock, Plus, Minus, AlertTriangle } from 'lucide-react';

export default function KasirView({
  menus,
  cart,
  getMaxServings,
  onAddToCart,
  onUpdateQty,
  onClearCart,
  onCheckout,
  trxNumber,
}) {
  const [searchQuery, setSearchQuery] = useState('');
  const [activeCategory, setActiveCategory] = useState('Semua');
  const [paymentMethod, setPaymentMethod] = useState('QRIS');

  const categories = ['Semua', 'Coffee', 'Non-Coffee', 'Signature'];

  const filteredMenus = menus.filter(
    (m) =>
      (activeCategory === 'Semua' || m.category === activeCategory) &&
      m.name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const cartEntries = Object.entries(cart);
  const totalQty = cartEntries.reduce((sum, [, qty]) => sum + qty, 0);
  const totalPrice = cartEntries.reduce((sum, [id, qty]) => {
    const item = menus.find((m) => m.id === id);
    return sum + (item ? item.price * qty : 0);
  }, 0);

  const formatRp = (num) => 'Rp ' + num.toLocaleString('id-ID');

  return (
    <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-5 grid grid-cols-1 lg:grid-cols-12 gap-6">
      <div className="lg:col-span-8 flex flex-col gap-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="relative w-full sm:w-72">
            <Search className="w-4 h-4 text-gray-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Cari menu kopi atau non-kopi..."
              className="bg-white border border-[#E6E0D6] rounded-xl pl-10 pr-4 py-2.5 text-sm w-full focus:outline-none focus:border-[#C87D4B]"
            />
          </div>

          <div className="grid grid-cols-4 sm:flex gap-1.5 sm:gap-2 text-[11px] sm:text-xs font-semibold">
            {categories.map((cat) => (
              <button
                key={cat}
                onClick={() => setActiveCategory(cat)}
                className={`py-2 px-2 sm:px-4 rounded-full text-center transition ${
                  activeCategory === cat
                    ? 'bg-[#2C1E16] text-white'
                    : 'bg-white border border-[#E6E0D6] text-gray-700 hover:border-gray-400'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3.5 sm:gap-4">
          {filteredMenus.map((menu) => {
            const { max, missing } = getMaxServings(menu);
            const inCart = cart[menu.id] || 0;
            const isOut = max === 0;
            const isLow = max > 0 && max <= 3;

            return (
              <div
                key={menu.id}
                onClick={() => !isOut && onAddToCart(menu.id)}
                className={`bg-white rounded-2xl border p-3.5 shadow-2xs flex flex-col justify-between transition ${
                  isOut
                    ? 'border-red-200 opacity-75 cursor-not-allowed'
                    : isLow
                    ? 'border-2 border-amber-500 cursor-pointer'
                    : 'border-[#E6E0D6] hover:border-[#C87D4B] cursor-pointer'
                }`}
              >
                <div>
                  <div className="flex justify-between items-center mb-2.5 gap-1">
                    <span
                      className={`text-[10px] font-bold px-2 py-0.5 rounded-full flex items-center gap-1 ${
                        isOut
                          ? 'bg-red-100 text-red-700'
                          : isLow
                          ? 'bg-amber-100 text-amber-800'
                          : 'bg-emerald-100 text-emerald-700'
                      }`}
                    >
                      {isOut && <Lock className="w-2.5 h-2.5" />}
                      {isOut ? 'Habis' : isLow ? `Menipis • ${max} cup` : `Tersedia • ${max} cup`}
                    </span>
                    {inCart > 0 && (
                      <span className="w-5 h-5 rounded-full bg-[#2C1E16] text-white text-[11px] font-bold flex items-center justify-center">
                        {inCart}
                      </span>
                    )}
                  </div>

                  <div
                    className={`h-20 rounded-xl flex items-center justify-center text-3xl mb-2.5 ${
                      isOut ? 'bg-gray-100 grayscale' : 'bg-[#FAF8F5]'
                    }`}
                  >
                    {menu.icon}
                  </div>

                  <h3 className={`font-bold text-sm leading-snug ${isOut ? 'text-gray-500' : 'text-[#2C1E16]'}`}>
                    {menu.name}
                  </h3>
                  <p className={`text-[11px] mt-0.5 line-clamp-1 ${isOut ? 'text-red-600 font-semibold' : 'text-gray-500'}`}>
                    {isOut ? `${missing} Kosong` : menu.desc}
                  </p>
                </div>

                <div className="flex items-center justify-between mt-3 pt-2.5 border-t border-[#E6E0D6]">
                  <span className={`font-bold text-sm ${isOut ? 'text-gray-400' : 'text-[#2C1E16]'}`}>
                    {formatRp(menu.price)}
                  </span>
                  <span
                    className={`w-7 h-7 rounded-full text-white font-bold text-sm flex items-center justify-center ${
                      isOut ? 'bg-gray-300' : 'bg-[#C87D4B]'
                    }`}
                  >
                    {isOut ? '✕' : <Plus className="w-4 h-4" />}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      <div className="lg:col-span-4 bg-white rounded-2xl border border-[#E6E0D6] p-5 shadow-sm flex flex-col justify-between h-fit lg:sticky lg:top-28">
        <div>
          <div className="flex justify-between items-start pb-3.5 border-b border-[#E6E0D6]">
            <div>
              <div className="flex items-center gap-2">
                <h2 className="font-bold text-base text-[#2C1E16]">Pesanan Baru</h2>
                <span className="text-[11px] font-bold px-2 py-0.5 rounded bg-stone-100 text-stone-600">
                  #TRX-0{trxNumber}
                </span>
              </div>
              <p className="text-[11px] text-gray-500 mt-0.5">Validasi takaran resep otomatis aktif</p>
            </div>
            {cartEntries.length > 0 && (
              <button onClick={onClearCart} className="text-xs text-red-600 hover:underline font-semibold">
                Kosongkan
              </button>
            )}
          </div>

          <div className="divide-y divide-[#E6E0D6] max-h-80 overflow-y-auto my-1">
            {cartEntries.length === 0 ? (
              <div className="py-10 text-center text-xs text-gray-400">
                Belum ada menu dipilih.
                <br />
                Ketuk kartu menu untuk menambahkan.
              </div>
            ) : (
              cartEntries.map(([menuId, qty]) => {
                const menu = menus.find((m) => m.id === menuId);
                if (!menu) return null;
                const { max } = getMaxServings(menu);
                const reachedLimit = qty >= max;

                return (
                  <div key={menuId} className="py-3">
                    <div className="flex justify-between items-center gap-2">
                      <div className="min-w-0">
                        <h4 className="font-bold text-xs sm:text-sm text-[#2C1E16] truncate">{menu.name}</h4>
                        <p className="text-[11px] text-gray-500">{formatRp(menu.price)} / cup</p>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        <button
                          onClick={() => onUpdateQty(menu.id, -1)}
                          className="w-7 h-7 rounded-full bg-stone-100 hover:bg-stone-200 flex items-center justify-center"
                        >
                          <Minus className="w-3.5 h-3.5" />
                        </button>
                        <span className="text-xs font-bold w-4 text-center">{qty}</span>
                        <button
                          onClick={() => onUpdateQty(menu.id, 1)}
                          disabled={reachedLimit}
                          className={`w-7 h-7 rounded-full flex items-center justify-center ${
                            reachedLimit
                              ? 'bg-gray-200 text-gray-400 cursor-not-allowed'
                              : 'bg-[#C87D4B] text-white'
                          }`}
                        >
                          <Plus className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>

                    {reachedLimit && (
                      <p className="flex items-center gap-1.5 text-[11px] text-amber-800 bg-amber-50 border border-amber-200 px-2.5 py-1 rounded-lg mt-2 font-medium">
                        <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
                        Maksimal {max} cup (batas stok bahan saat ini)
                      </p>
                    )}
                  </div>
                );
              })
            )}
          </div>
        </div>

        <div className="pt-4 mt-2 border-t border-[#E6E0D6]">
          <p className="text-xs font-semibold text-gray-600 mb-2">Metode Pembayaran</p>
          <div className="grid grid-cols-2 gap-2 mb-4 text-xs font-bold">
            {['QRIS', 'Tunai'].map((method) => (
              <button
                key={method}
                onClick={() => setPaymentMethod(method)}
                className={`py-2.5 rounded-xl border transition ${
                  paymentMethod === method
                    ? 'bg-[#2C1E16] text-white border-[#2C1E16]'
                    : 'bg-white text-gray-600 border-[#E6E0D6] hover:bg-stone-50'
                }`}
              >
                {method}
              </button>
            ))}
          </div>

          <div className="space-y-1.5 text-xs mb-4 bg-[#FAF8F5] p-3 rounded-xl border border-[#E6E0D6]">
            <div className="flex justify-between text-gray-500">
              <span>Total Item</span>
              <span className="font-semibold text-[#2C1E16]">{totalQty} Cup</span>
            </div>
            <div className="flex justify-between items-center pt-1 border-t border-[#E6E0D6]">
              <span className="font-bold text-sm text-[#2C1E16]">Total Bayar</span>
              <span className="font-extrabold text-lg text-[#2C1E16]">{formatRp(totalPrice)}</span>
            </div>
          </div>

          <button
            disabled={cartEntries.length === 0}
            onClick={() => onCheckout(paymentMethod)}
            className="w-full py-3.5 rounded-xl bg-[#C87D4B] text-white font-bold text-sm shadow-sm hover:opacity-95 transition disabled:opacity-40 disabled:cursor-not-allowed"
          >
            Proses Pesanan & Potong Stok
          </button>
        </div>
      </div>
    </main>
  );
}