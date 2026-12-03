/* 解禁の畑 — service worker
   ゲームを更新したら、次行の版番号を1つ上げてから push すること。
   版番号を上げないと、端末側は古いキャッシュを返し続ける。 */
const CACHE = 'kaikin-v32';
const ASSETS = [
  './',
  './index.html',
  './manifest.json',
  './icon-512.png',
  './icon-192.png',
  './icon-maskable-512.png',
  './img/item/branch.png',
  './img/item/stone.png',
  './img/item/log.png',
  './img/item/plank.png',
  './img/item/wheat.png',
  './img/item/flour.png',
  './img/item/sawdust.png',
  './img/item/dung.png',
  './img/item/bark.png',
  './img/item/manure.png',
  './img/item/bread.png',
  './img/item/potato.png',
  './img/item/baked.png',
  './img/item/berry.png',
  './img/item/herb.png',
  './img/item/cobweb.png',
  './img/item/cuore.png',
  './img/item/copper.png',
  './img/item/thread.png',
  './img/item/cloth.png',
  './img/item/rope.png',
  './img/item/meat.png',
  './img/item/hide.png',
  './img/item/fish.png',
  './img/item/riverfish.png',
  './img/item/cavefish.png',
  './img/item/himono.png',
  './img/item/salt.png',
  './img/item/spice.png',
  './img/item/feed.png',
  './img/item/cage.png',
  './img/item/trap.png',
  './img/item/egg.png',
  './img/item/milk.png',
  './img/item/cheese.png',
  './img/item/jerky.png',
  './img/item/soup.png',
  './img/item/pie.png',
  './img/item/grilled.png',
  './img/item/cornbread.png',
  './img/item/fame.png',
  './img/item/steel.png',
  './img/item/cseed.png',
  './img/item/corn.png',
  './img/item/ore.png',
  './img/item/iron.png',
  './img/item/sand.png',
  './img/item/water.png',
  './img/item/charcoal.png',
  './img/item/glass.png',
  './img/item/clay.png',
  './img/item/brick.png',
  './img/item/workbench.png',
  './img/item/mill.png',
  './img/item/furnace.png',
  './img/item/farm.png',
  './img/item/crate.png',
  './img/item/vault.png',
  './img/item/bellows.png',
  './img/item/firebrick.png',
  './img/item/compost.png',
  './img/item/pantry.png',
  './img/item/loom.png',
  './img/item/kitchen.png',
  './img/item/chicken.png',
  './img/item/goat.png',
  './img/item/trader.png',
  './img/item/smith.png',
  './img/item/herbalist.png',
  './img/item/stone_axe.png',
  './img/item/pickaxe.png',
  './img/item/iron_axe.png',
  './img/item/shovel.png',
  './img/item/bucket.png',
  './img/item/lantern.png',
  './img/item/rod.png',
  './img/item/rod2.png',
  './img/item/cart.png',
  './img/item/boat.png',
  './img/item/steeltool.png',
  './img/item/charm.png'
];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(CACHE)
      .then((c) => c.addAll(ASSETS))
      .then(() => self.skipWaiting())
      .catch(() => {})
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))
      ))
      .then(() => self.clients.claim())
      .catch(() => {})
  );
});

/* 画面そのものかどうか */
function isPage(req) {
  if (req.mode === 'navigate') return true;
  try {
    const u = new URL(req.url);
    return u.pathname.endsWith('/') || u.pathname.endsWith('/index.html');
  } catch (err) {
    return false;
  }
}

self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;

  if (isPage(e.request)) {
    /* 画面は、まず新しい物を取りに行く。取れたら控えも入れ替える。
       取れなければ控えを出す（圏外でもそのまま遊べる） */
    e.respondWith(
      fetch(e.request)
        .then((res) => {
          /* 中身が正しいときだけ控えを入れ替える。
             404 や 503 を控えに入れると、次からそれが出続ける */
          if (!res || !res.ok) throw new Error('bad response');
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(e.request, copy)).catch(() => {});
          return res;
        })
        .catch(() => caches.match(e.request)
          .then((hit) => hit || caches.match('./index.html')))
    );
    return;
  }

  /* 画像や manifest は控え優先。数が多く、めったに変わらない */
  e.respondWith(
    caches.match(e.request).then((hit) => hit || fetch(e.request))
  );
});
