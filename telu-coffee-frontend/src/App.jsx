import React, { useEffect, useState } from 'react';
import Header from './components/Header';
import KasirView from './components/KasirView';
import BaristaView from './components/BaristaView';
import StokView from './components/StokView';
import ForecastView from './components/ForecastView';
import { CoffeeApiService, INITIAL_INGREDIENTS } from './services/api';

export default function App() {
  const [activeTab, setActiveTab] = useState('kasir');
  const [ingredients, setIngredients] = useState([]);
  const [menus, setMenus] = useState([]);
  const [forecast, setForecast] = useState(null);
  const [cart, setCart] = useState({ M2: 2, M1: 1 });
  const [trxNumber, setTrxNumber] = useState(43);
  const [toast, setToast] = useState('');
  const [baristaQueue, setBaristaQueue] = useState([
    {
      id: 'TRX-042',
      time: '14:25',
      method: 'QRIS',
      status: 'Menunggu',
      items: [
        { name: 'Es Kopi Susu Gula Aren', qty: 2, note: 'Less Ice' },
        { name: 'Iced Americano', qty: 1, note: 'Normal' },
      ],
    },
    {
      id: 'TRX-041',
      time: '14:20',
      method: 'Tunai',
      status: 'Sedang Diracik',
      items: [{ name: 'Manual Brew V60', qty: 1, note: '15gr Arabika' }],
    },
  ]);

  useEffect(() => {
    CoffeeApiService.fetchInitialData().then((data) => {
      setIngredients(data.ingredients);
      setMenus(data.menus);
      setForecast(data.forecast);
    });
  }, []);

  const showToast = (msg) => {
    setToast(msg);
    setTimeout(() => setToast(''), 3000);
  };

  const getMaxServings = (menu) => {
    let minPortions = Infinity;
    let missingIngredient = null;

    for (const [ingId, amount] of Object.entries(menu.recipe)) {
      const ing = ingredients.find((i) => i.id === ingId);
      if (!ing) continue;
      const possible = Math.floor(ing.stock / amount);
      if (possible < minPortions) {
        minPortions = possible;
        if (possible === 0) missingIngredient = ing.name;
      }
    }
    return { max: minPortions === Infinity ? 0 : minPortions, missing: missingIngredient };
  };

  const handleAddToCart = (menuId) => {
    const menu = menus.find((m) => m.id === menuId);
    const { max } = getMaxServings(menu);
    const currentQty = cart[menuId] || 0;

    if (currentQty < max) {
      setCart({ ...cart, [menuId]: currentQty + 1 });
    } else {
      showToast('⚠️ Jumlah pesanan sudah mencapai batas stok bahan baku!');
    }
  };

  const handleUpdateQty = (menuId, delta) => {
    const menu = menus.find((m) => m.id === menuId);
    const { max } = getMaxServings(menu);
    const nextQty = (cart[menuId] || 0) + delta;

    const updated = { ...cart };
    if (nextQty <= 0) {
      delete updated[menuId];
    } else if (nextQty <= max) {
      updated[menuId] = nextQty;
    }
    setCart(updated);
  };

  const handleCheckout = async (paymentMethod) => {
    const entries = Object.entries(cart);
    if (entries.length === 0) return;

    await CoffeeApiService.submitTransaction({ items: cart, paymentMethod });

    const nextIngredients = ingredients.map((ing) => ({ ...ing }));
    const orderItems = [];

    for (const [menuId, qty] of entries) {
      const menu = menus.find((m) => m.id === menuId);
      orderItems.push({ name: menu.name, qty, note: 'Standar' });
      for (const [ingId, amount] of Object.entries(menu.recipe)) {
        const target = nextIngredients.find((i) => i.id === ingId);
        if (target) target.stock = Math.max(0, target.stock - amount * qty);
      }
    }

    setIngredients(nextIngredients);
    setBaristaQueue([
      {
        id: `TRX-0${trxNumber}`,
        time: 'Baru saja',
        method: paymentMethod,
        status: 'Menunggu',
        items: orderItems,
      },
      ...baristaQueue,
    ]);
    setTrxNumber((n) => n + 1);
    setCart({});
    showToast('✅ Transaksi berhasil! Stok bahan baku otomatis terpotong.');
  };

  const handleRestock = async (ingId, amount) => {
    await CoffeeApiService.restockIngredient(ingId, amount);
    setIngredients((prev) =>
      prev.map((ing) => (ing.id === ingId ? { ...ing, stock: ing.stock + amount } : ing))
    );
    showToast(`📦 Restock +${amount.toLocaleString('id-ID')} berhasil ditambahkan!`);
  };

  const handleAdvanceOrder = (index) => {
    setBaristaQueue((prev) =>
      prev.map((order, idx) =>
        idx === index
          ? { ...order, status: order.status === 'Menunggu' ? 'Sedang Diracik' : 'Selesai' }
          : order
      )
    );
  };

  const handleReset = () => {
    setIngredients(structuredClone(INITIAL_INGREDIENTS));
    setCart({ M2: 2, M1: 1 });
    setTrxNumber(43);
    showToast('↻ Data simulasi dikembalikan ke kondisi awal');
  };

  const activeBaristaCount = baristaQueue.filter((o) => o.status !== 'Selesai').length;
  const criticalIngredients = ingredients.filter((i) => i.stock <= i.min);

  return (
    <div className="min-h-screen flex flex-col">
      <Header
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        activeBaristaCount={activeBaristaCount}
        onReset={handleReset}
      />

      {criticalIngredients.length > 0 && (
        <div className="bg-amber-100 border-b border-amber-300 px-4 sm:px-6 py-2.5">
          <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-2 text-xs text-amber-950">
            <div className="flex items-center gap-2 font-medium">
              <span className="px-2 py-0.5 rounded bg-amber-600 text-white font-bold text-[10px]">
                PERINGATAN STOK
              </span>
              <span>
                Bahan kritis:{' '}
                <strong>
                  {criticalIngredients.map((i) => `${i.name} (${i.stock} ${i.unit})`).join(', ')}
                </strong>
              </span>
            </div>
            <button
              onClick={() => setActiveTab('stok')}
              className="font-bold text-amber-900 underline hover:text-amber-700"
            >
              Cek Dasbor Stok →
            </button>
          </div>
        </div>
      )}

      {toast && (
        <div className="fixed bottom-5 left-1/2 -translate-x-1/2 z-50 bg-[#2C1E16] text-white text-xs font-semibold px-4 py-3 rounded-xl shadow-xl border border-amber-500/40 whitespace-nowrap">
          {toast}
        </div>
      )}

      {activeTab === 'kasir' && (
        <KasirView
          menus={menus}
          cart={cart}
          getMaxServings={getMaxServings}
          onAddToCart={handleAddToCart}
          onUpdateQty={handleUpdateQty}
          onClearCart={() => setCart({})}
          onCheckout={handleCheckout}
          trxNumber={trxNumber}
        />
      )}

      {activeTab === 'barista' && (
        <BaristaView queue={baristaQueue} onAdvanceOrder={handleAdvanceOrder} />
      )}

      {activeTab === 'stok' && (
        <StokView ingredients={ingredients} onRestock={handleRestock} />
      )}

      {activeTab === 'forecast' && forecast && <ForecastView forecast={forecast} />}
    </div>
  );
}