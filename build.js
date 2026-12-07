// Vercel 빌드: index.html + 날짜 JSON을 public/에 복사하고 날짜 목록 index.json 생성
const fs = require('fs');
fs.mkdirSync('public/data', { recursive: true });
fs.copyFileSync('index.html', 'public/index.html');
const d = fs.readdirSync('data').filter(f => /^\d{4}-\d{2}-\d{2}\.json$/.test(f)).sort().reverse();
d.forEach(f => fs.copyFileSync('data/' + f, 'public/data/' + f));
fs.writeFileSync('public/data/index.json', JSON.stringify(d));
