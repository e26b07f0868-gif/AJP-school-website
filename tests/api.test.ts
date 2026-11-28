import assert from 'node:assert/strict';
import test from 'node:test';
import {
  handleGetAdmissions,
  handlePostAdmission,
  type AdmissionRecord,
  type AdmissionsStore,
} from '../api/admissions.js';
import {
  buildAdmissionEmail,
  escapeHtml,
  getNotificationProvider,
  type NotificationPayload,
} from '../lib/notify.js';
import {
  escapeCsvCell,
  normalizeMobile,
  verifyAdminToken,
  type AdmissionInput,
} from '../lib/validation.js';

function createMockStore(initial: AdmissionRecord[] = []): AdmissionsStore & {
  records: AdmissionRecord[];
  rateLimitHits: number;
  forceRateLimit: boolean;
} {
  const records = [...initial];
  let rateLimitHits = 0;
  const store = {
    records,
    get rateLimitHits() {
      return rateLimitHits;
    },
    forceRateLimit: false,
    async checkRateLimit() {
      rateLimitHits += 1;
      if (store.forceRateLimit) {
        return { allowed: false, remaining: 0, retryAfterSeconds: 900 };
      }
      return { allowed: true, remaining: 4, retryAfterSeconds: 0 };
    },
    async findRecentDuplicate(mobileNumber: string, studentName: string) {
      const match = records.find(
        (r) =>
          r.mobile_number === mobileNumber &&
          r.student_name.toLowerCase() === studentName.toLowerCase()
      );
      return match ? { reference_code: match.reference_code } : null;
    },
    async insertAdmission(input: AdmissionInput, referenceCode: string) {
      const createdAt = new Date().toISOString();
      records.unshift({
        id: records.length + 1,
        reference_code: referenceCode,
        student_name: input.studentName,
        grade_apply: input.gradeApply,
        parent_name: input.parentName,
        mobile_number: input.mobileNumber,
        email_addr: input.emailAddr,
        location_area: input.locationArea,
        whatsapp_opt: input.whatsappOpt,
        status: 'new',
        created_at: createdAt,
      });
      return { reference_code: referenceCode, created_at: createdAt };
    },
    async listAdmissions({ limit, offset, grade }: { limit: number; offset: number; grade?: string }) {
      const filtered = grade ? records.filter((r) => r.grade_apply === grade) : records;
      return {
        rows: filtered.slice(offset, offset + limit),
        total: filtered.length,
      };
    },
  };
  return store;
}

function jsonRequest(body: unknown, headers: Record<string, string> = {}) {
  return new Request('https://ajp-school.example/api/admissions', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'x-forwarded-for': '203.0.113.42',
      ...headers,
    },
    body: JSON.stringify(body),
  });
}

test('POST /api/admissions saves valid inquiry and returns reference code', async () => {
  const store = createMockStore();
  const res = await handlePostAdmission(
    jsonRequest({
      studentName: '  Aryan   Sharma  ',
      gradeApply: 'Class 11 Science (Non-Med)',
      parentName: 'Rajesh Sharma',
      mobileNumber: '+91 98132-14335',
      emailAddr: 'PARENT@Example.com',
      locationArea: 'Sohna City',
      whatsappOpt: true,
      website: '',
    }),
    () => store
  );

  assert.equal(res.status, 201);
  const data = (await res.json()) as { ok: boolean; referenceCode: string };
  assert.equal(data.ok, true);
  assert.match(data.referenceCode, /^AJP-2026-[0-9A-F]{6}$/);
  assert.equal(store.records.length, 1);
  assert.equal(store.records[0]?.student_name, 'Aryan Sharma');
  assert.equal(store.records[0]?.mobile_number, '9813214335');
  assert.equal(store.records[0]?.email_addr, 'parent@example.com');
});

test('POST /api/admissions rejects invalid fields with 400', async () => {
  const store = createMockStore();
  const res = await handlePostAdmission(
    jsonRequest({
      studentName: 'A',
      gradeApply: 'Invalid Grade',
      parentName: 'Rajesh',
      mobileNumber: '12345',
    }),
    () => store
  );

  assert.equal(res.status, 400);
  const data = (await res.json()) as { ok: boolean; error: string };
  assert.equal(data.ok, false);
  assert.equal(store.records.length, 0);
});

test('POST /api/admissions silently blocks honeypot bot submissions', async () => {
  const store = createMockStore();
  const res = await handlePostAdmission(
    jsonRequest({
      studentName: 'Bot Student',
      gradeApply: 'Kindergarten (KG)',
      parentName: 'Bot Parent',
      mobileNumber: '9876543210',
      website: 'https://spam.example',
    }),
    () => store
  );

  assert.equal(res.status, 201);
  assert.equal(store.records.length, 0);
  assert.equal(store.rateLimitHits, 0);
});

test('POST /api/admissions enforces rate limiting with 429', async () => {
  const store = createMockStore();
  store.forceRateLimit = true;
  const res = await handlePostAdmission(
    jsonRequest({
      studentName: 'Aryan Sharma',
      gradeApply: 'Class 1 to 5',
      parentName: 'Rajesh Sharma',
      mobileNumber: '9876543210',
    }),
    () => store
  );

  assert.equal(res.status, 429);
  assert.equal(res.headers.get('retry-after'), '900');
  assert.equal(store.records.length, 0);
});

test('POST /api/admissions prevents accidental duplicate submissions', async () => {
  const store = createMockStore();
  const payload = {
    studentName: 'Aryan Sharma',
    gradeApply: 'Class 6 to 8',
    parentName: 'Rajesh Sharma',
    mobileNumber: '9876543210',
  };

  const first = await handlePostAdmission(jsonRequest(payload), () => store);
  assert.equal(first.status, 201);
  const firstData = (await first.json()) as { referenceCode: string };

  const second = await handlePostAdmission(jsonRequest(payload), () => store);
  assert.equal(second.status, 200);
  const secondData = (await second.json()) as { duplicate: boolean; referenceCode: string };
  assert.equal(secondData.duplicate, true);
  assert.equal(secondData.referenceCode, firstData.referenceCode);
  assert.equal(store.records.length, 1);
});

test('GET /api/admissions requires valid Bearer token and supports CSV export', async () => {
  const secret = 'super-secret-admin-key-1234567890';
  const store = createMockStore([
    {
      id: 1,
      reference_code: 'AJP-2026-ABC123',
      student_name: '=CMD|calc',
      grade_apply: 'Class 1 to 5',
      parent_name: 'Rajesh, Sharma',
      mobile_number: '9813214335',
      email_addr: null,
      location_area: 'Sohna',
      whatsapp_opt: true,
      status: 'new',
      created_at: '2026-11-27T12:00:00.000Z',
    },
  ]);

  // Missing auth -> 401
  const unauth = await handleGetAdmissions(
    new Request('https://ajp-school.example/api/admissions'),
    () => store,
    secret
  );
  assert.equal(unauth.status, 401);

  // Valid JSON request -> 200
  const okJson = await handleGetAdmissions(
    new Request('https://ajp-school.example/api/admissions?limit=10', {
      headers: { Authorization: `Bearer ${secret}` },
    }),
    () => store,
    secret
  );
  assert.equal(okJson.status, 200);
  const body = (await okJson.json()) as { ok: boolean; total: number; data: AdmissionRecord[] };
  assert.equal(body.ok, true);
  assert.equal(body.total, 1);

  // CSV export sanitizes spreadsheet formulas
  const okCsv = await handleGetAdmissions(
    new Request('https://ajp-school.example/api/admissions?format=csv', {
      headers: { Authorization: `Bearer ${secret}` },
    }),
    () => store,
    secret
  );
  assert.equal(okCsv.status, 200);
  const csvText = await okCsv.text();
  assert.match(csvText, /'=CMD\|calc/);
  assert.match(csvText, /"Rajesh, Sharma"/);
});

test('validation helpers handle mobile normalization, constant-time auth, and CSV escaping', () => {
  assert.equal(normalizeMobile('+91 98132 14335'), '9813214335');
  assert.equal(normalizeMobile('09813214335'), '9813214335');
  assert.equal(verifyAdminToken('Bearer my-secret-token-value', 'my-secret-token-value'), true);
  assert.equal(verifyAdminToken('Bearer wrong', 'my-secret-token-value'), false);
  assert.equal(escapeCsvCell('=1+1'), "'=1+1");
  assert.equal(escapeCsvCell('Hello, "World"'), '"Hello, ""World"""');
});

test('notification builder escapes HTML and detects configured email provider', async () => {
  assert.equal(getNotificationProvider({}), 'unconfigured');
  assert.equal(getNotificationProvider({ RESEND_API_KEY: 're_test_123' }), 'resend');
  assert.equal(
    getNotificationProvider({ GMAIL_USER: 'school@gmail.com', GMAIL_APP_PASSWORD: 'abcd' }),
    'gmail'
  );
  assert.equal(escapeHtml('<script>alert("x")</script>'), '&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;');

  const received: NotificationPayload[] = [];
  const store = createMockStore();
  const res = await handlePostAdmission(
    jsonRequest({
      studentName: 'Meera <script>',
      gradeApply: 'Class 1 to 5',
      parentName: 'Sunita Devi',
      mobileNumber: '9813214335',
      emailAddr: 'sunita@example.com',
      locationArea: 'Sohna',
      whatsappOpt: true,
    }),
    () => store,
    async (p) => {
      received.push(p);
    }
  );
  assert.equal(res.status, 201);
  assert.equal(received.length, 1);
  const mail = buildAdmissionEmail(received[0]!);
  assert.match(mail.subject, /Meera <script>/);
  assert.match(mail.html, /Meera &lt;script&gt;/);
  assert.match(mail.html, /https:\/\/wa\.me\/919813214335/);
});
