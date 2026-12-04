// /kunye/ sayfasının içerik sağlayıcı bilgileri (5651 sayılı Kanun m.3, Yönetmelik m.5).
// Elle düzenlemeyin: site/araclar/kunye_doldur.py bu dosyayı uygulamanın gizlilik politikasındaki
// veri sorumlusu bilgilerinden baştan yazar; künye ile yasal metinler böylece hep aynı kalır.
// Köşeli parantezli değer = henüz doldurulmadı. O durumda yayın derlemesi (astro build) bilerek durur.
export const KUNYE = {
  ad: "[Veri sorumlusu adı/unvanı]",
  adres: "[Adres]",
  eposta: "destek@bilsemnova.com",
  // Boşsa sayfada telefon satırı çıkmaz.
  telefon: "",
};
