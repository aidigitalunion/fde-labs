// k6 load test (https://k6.io, open source).  k6 run loadtest/k6.js   or   BASE_URL=http://localhost:8080 k6 run loadtest/k6.js
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  stages: [
    { duration: '20s', target: 5 },
    { duration: '40s', target: 20 },
    { duration: '20s', target: 0 },
  ],
  thresholds: {
    http_req_failed: ['rate<0.01'],          // < 1% errors
    http_req_duration: ['p(95)<3000'],       // p95 < 3 s  (with LLM_PROVIDER=mock it is a few ms; with a real model, re-baseline)
  },
};

const BASE = __ENV.BASE_URL || 'http://localhost:8000';
const QUESTIONS = [
  'Within how many hours must a deviation be recorded?',
  'Within which limits are cold rooms controlled?',
  'How many consecutive cleaning runs are needed for cleaning validation?',
  'When is the CAPA effectiveness check performed?',
];

export default function () {
  const q = QUESTIONS[Math.floor(Math.random() * QUESTIONS.length)];
  const res = http.post(`${BASE}/ask`, JSON.stringify({ question: q }), { headers: { 'Content-Type': 'application/json' } });
  check(res, { 'status 200': (r) => r.status === 200, 'has citation': (r) => r.json('citations').length > 0 });
  sleep(1);
}
