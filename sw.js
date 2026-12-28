/* 수업·보충 알림만 맡는다. 화면이나 자료는 저장하지 않는다(늘 새 화면이 보이게). */
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('push', e => {
  let m = {}; try { m = e.data ? e.data.json() : {}; } catch (_) {}
  e.waitUntil(self.registration.showNotification(m.title || '수학 런닝메이트', { body: m.body || '홈페이지에서 오늘 일정을 확인해 주세요.', icon: 'icon-192.png', tag: m.tag || 'rm', lang: 'ko' }));
});
self.addEventListener('notificationclick', e => {
  e.notification.close();
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(L => { const w = L.find(c => c.url.startsWith(self.registration.scope)); return w ? w.focus() : self.clients.openWindow('./'); }));
});
