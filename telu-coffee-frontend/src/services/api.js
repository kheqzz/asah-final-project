// Ubah menjadi false jika URL Backend & AI API tim sudah siap dihubungkan
const USE_MOCK_API = true;
const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000/api';

export const INITIAL_INGREDIENTS = [
  { id: 'B1', name: 'Biji Kopi Arabika', unit: 'gr', stock: 2450, min: 500, max: 3000 },
  { id: 'B2', name: 'Susu UHT Full Cream', unit: 'ml', stock: 350, min: 600, max: 3000 },
  { id: 'B3', name: 'Sirup Gula Aren', unit: 'ml', stock: 1200, min: 300, max: 1500 },
  { id: 'B4', name: 'Bubuk Matcha Ceremonial', unit: 'gr', stock: 0, min: 100, max: 500 },
  { id: 'B5', name: 'Cokelat Belgian', unit: 'gr', stock: 800, min: 200, max: 1000 },
];

export const INITIAL_MENUS = [
  { id: 'M1', name: 'Iced Americano', category: 'Coffee', price: 15000, desc: 'Double Espresso, Air Mineral', icon: '🧊', recipe: { B1: 18 } },
  { id: 'M2', name: 'Es Kopi Susu Gula Aren', category: 'Coffee', price: 18000, desc: 'Espresso, Susu UHT, Gula Aren', icon: '🥤', recipe: { B1: 18, B2: 150, B3: 25 } },
  { id: 'M3', name: 'Iced Matcha Latte', category: 'Non-Coffee', price: 22000, desc: 'Matcha Ceremonial, Susu UHT', icon: '🍵', recipe: { B4: 15, B2: 160 } },
  { id: 'M4', name: 'Iced Caffè Latte', category: 'Coffee', price: 20000, desc: 'Double Espresso, Susu UHT', icon: '☕', recipe: { B1: 18, B2: 175 } },
  { id: 'M5', name: 'Signature Belgian Choco', category: 'Signature', price: 23000, desc: 'Belgian Choco, Susu UHT', icon: '🍫', recipe: { B5: 30, B2: 150 } },
  { id: 'M6', name: 'Manual Brew V60', category: 'Coffee', price: 19000, desc: 'Single Origin Arabika 15gr', icon: '🫖', recipe: { B1: 15 } },
];

export const INITIAL_FORECAST = {
  chartTitle: 'Proyeksi Konsumsi Susu UHT (Liter / Hari)',
  chartSubtitle: 'Analisis pola historis 7 hari terakhir vs prediksi akhir pekan',
  series: [
    { day: 'Sen', value: 4.5, type: 'historical' },
    { day: 'Sel', value: 5.1, type: 'historical' },
    { day: 'Rab', value: 4.2, type: 'historical' },
    { day: 'Kam', value: 5.8, type: 'historical' },
    { day: 'Jum', value: 6.4, type: 'predicted' },
    { day: 'Sab', value: 7.0, type: 'predicted' },
  ],
  recommendations: [
    {
      id: 'REC-1',
      ingredientName: 'Bubuk Matcha Ceremonial',
      priority: 'HIGH',
      badge: 'PRIORITAS 1',
      message: 'Stok kosong (0 gr), menyebabkan menu Iced Matcha Latte terkunci.',
      actionText: 'Rekomendasi restock: +500 gr',
    },
    {
      id: 'REC-2',
      ingredientName: 'Susu UHT Full Cream',
      priority: 'MEDIUM',
      badge: 'MENIPIS',
      message: 'Sisa stok hanya cukup untuk 2 cup. Permintaan akhir pekan naik ~18%.',
      actionText: 'Disarankan restock: +15 Liter hari ini',
    },
    {
      id: 'REC-3',
      ingredientName: 'Biji Kopi Arabika',
      priority: 'SAFE',
      badge: 'AMAN',
      message: 'Stok mencukupi hingga 3 hari ke depan (±136 porsi).',
      actionText: 'Belum perlu belanja ulang',
    },
  ],
};

export const CoffeeApiService = {
  async fetchInitialData() {
    if (USE_MOCK_API) {
      return {
        ingredients: structuredClone(INITIAL_INGREDIENTS),
        menus: INITIAL_MENUS,
        forecast: INITIAL_FORECAST,
      };
    }
    const [ingRes, menuRes, forecastRes] = await Promise.all([
      fetch(`${BASE_URL}/ingredients`).then((r) => r.json()),
      fetch(`${BASE_URL}/menus`).then((r) => r.json()),
      fetch(`${BASE_URL}/forecast`).then((r) => r.json()),
    ]);
    return { ingredients: ingRes, menus: menuRes, forecast: forecastRes };
  },

  async submitTransaction(payload) {
    if (USE_MOCK_API) {
      return { success: true };
    }
    const res = await fetch(`${BASE_URL}/transactions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return res.json();
  },

  async restockIngredient(ingredientId, amount) {
    if (USE_MOCK_API) {
      return { success: true };
    }
    const res = await fetch(`${BASE_URL}/ingredients/${ingredientId}/restock`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ amount }),
    });
    return res.json();
  },
};