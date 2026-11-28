import { metric, waitUntil } from '@vercel/functions';
import { DatabaseNotConfiguredError, ensureSchema, getSql, type SqlClient } from '../lib/db.js';
import { sendAdmissionNotification, type NotificationPayload } from '../lib/notify.js';
import {
  checkRateLimit,
  getClientIp,
  hashIp,
  jsonResponse,
  type RateLimitResult,
} from '../lib/security.js';
import {
  admissionSchema,
  ALLOWED_GRADES,
  escapeCsvCell,
  generateReferenceCode,
  verifyAdminToken,
  type AdmissionInput,
} from '../lib/validation.js';

export interface AdmissionRecord {
  id: number;
  reference_code: string;
  student_name: string;
  grade_apply: string;
  parent_name: string;
  mobile_number: string;
  email_addr: string | null;
  location_area: string | null;
  whatsapp_opt: boolean;
  status: string;
  created_at: string;
}

export interface AdmissionsStore {
  checkRateLimit(ipHash: string): Promise<RateLimitResult>;
  findRecentDuplicate(
    mobileNumber: string,
    studentName: string
  ): Promise<{ reference_code: string } | null>;
  insertAdmission(
    input: AdmissionInput,
    referenceCode: string,
    ipHash: string
  ): Promise<{ reference_code: string; created_at: string }>;
  listAdmissions(opts: {
    limit: number;
    offset: number;
    grade?: string;
  }): Promise<{ rows: AdmissionRecord[]; total: number }>;
}

function createNeonStore(sql: SqlClient): AdmissionsStore {
  return {
    async checkRateLimit(ipHash: string) {
      await ensureSchema(sql);
      return checkRateLimit(sql, ipHash, 'admissions:post');
    },

    async findRecentDuplicate(mobileNumber: string, studentName: string) {
      await ensureSchema(sql);
      const rows = await sql`
        SELECT reference_code
        FROM admissions
        WHERE mobile_number = ${mobileNumber}
          AND lower(student_name) = lower(${studentName})
          AND created_at >= NOW() - INTERVAL '10 minutes'
        ORDER BY created_at DESC
        LIMIT 1
      `;
      if (rows[0]?.reference_code) {
        return { reference_code: String(rows[0].reference_code) };
      }
      return null;
    },

    async insertAdmission(input: AdmissionInput, referenceCode: string, ipHash: string) {
      await ensureSchema(sql);
      const rows = await sql`
        INSERT INTO admissions (
          reference_code,
          student_name,
          grade_apply,
          parent_name,
          mobile_number,
          email_addr,
          location_area,
          whatsapp_opt,
          ip_hash
        )
        VALUES (
          ${referenceCode},
          ${input.studentName},
          ${input.gradeApply},
          ${input.parentName},
          ${input.mobileNumber},
          ${input.emailAddr},
          ${input.locationArea},
          ${input.whatsappOpt},
          ${ipHash}
        )
        RETURNING reference_code, created_at
      `;
      const row = rows[0];
      return {
        reference_code: String(row?.reference_code ?? referenceCode),
        created_at: String(row?.created_at ?? new Date().toISOString()),
      };
    },

    async listAdmissions({ limit, offset, grade }) {
      await ensureSchema(sql);
      if (grade) {
        const [rows, countRows] = await Promise.all([
          sql`
            SELECT id, reference_code, student_name, grade_apply, parent_name,
                   mobile_number, email_addr, location_area, whatsapp_opt, status, created_at
            FROM admissions
            WHERE grade_apply = ${grade}
            ORDER BY created_at DESC
            LIMIT ${limit} OFFSET ${offset}
          `,
          sql`SELECT COUNT(*)::int AS total FROM admissions WHERE grade_apply = ${grade}`,
        ]);
        return {
          rows: rows as unknown as AdmissionRecord[],
          total: Number(countRows[0]?.total ?? 0),
        };
      }

      const [rows, countRows] = await Promise.all([
        sql`
          SELECT id, reference_code, student_name, grade_apply, parent_name,
                 mobile_number, email_addr, location_area, whatsapp_opt, status, created_at
          FROM admissions
          ORDER BY created_at DESC
          LIMIT ${limit} OFFSET ${offset}
        `,
        sql`SELECT COUNT(*)::int AS total FROM admissions`,
      ]);
      return {
        rows: rows as unknown as AdmissionRecord[],
        total: Number(countRows[0]?.total ?? 0),
      };
    },
  };
}

const MAX_BODY_BYTES = 8 * 1024; // 8 KB is plenty for an admission form

export async function handlePostAdmission(
  request: Request,
  storeFactory: () => AdmissionsStore = () => createNeonStore(getSql()),
  notifyFn: (payload: NotificationPayload) => Promise<unknown> = (p) =>
    sendAdmissionNotification(p)
): Promise<Response> {
  const startedAt = performance.now();
  let outcome = 'error';

  try {
    const contentType = request.headers.get('content-type') || '';
    if (!contentType.toLowerCase().includes('application/json')) {
      outcome = 'invalid_content_type';
      return jsonResponse(
        { ok: false, error: 'Content-Type must be application/json.' },
        415
      );
    }

    const rawText = await request.text();
    if (Buffer.byteLength(rawText, 'utf8') > MAX_BODY_BYTES) {
      outcome = 'payload_too_large';
      return jsonResponse({ ok: false, error: 'Request payload is too large.' }, 413);
    }

    let payload: unknown;
    try {
      payload = JSON.parse(rawText);
    } catch {
      outcome = 'invalid_json';
      return jsonResponse({ ok: false, error: 'Invalid JSON request body.' }, 400);
    }

    const parsed = admissionSchema.safeParse(payload);
    if (!parsed.success) {
      outcome = 'validation_error';
      const firstIssue = parsed.error.issues[0];
      return jsonResponse(
        {
          ok: false,
          error: firstIssue?.message || 'Please check the form fields and try again.',
          fields: parsed.error.flatten().fieldErrors,
        },
        400
      );
    }

    const data = parsed.data;

    // Silent honeypot rejection for bots
    if (data.website && data.website.trim().length > 0) {
      outcome = 'honeypot_blocked';
      return jsonResponse(
        {
          ok: true,
          referenceCode: generateReferenceCode(),
          message: 'Admission inquiry registered successfully.',
        },
        201
      );
    }

    const store = storeFactory();
    const ipHash = hashIp(getClientIp(request));

    const rateLimit = await store.checkRateLimit(ipHash);
    if (!rateLimit.allowed) {
      outcome = 'rate_limited';
      return jsonResponse(
        {
          ok: false,
          error: 'Too many inquiries submitted recently. Please wait a few minutes and try again.',
        },
        429,
        { 'Retry-After': String(rateLimit.retryAfterSeconds) }
      );
    }

    // Prevent accidental double-submissions within 10 minutes
    const existing = await store.findRecentDuplicate(data.mobileNumber, data.studentName);
    if (existing) {
      outcome = 'duplicate';
      return jsonResponse(
        {
          ok: true,
          duplicate: true,
          referenceCode: existing.reference_code,
          message: `Inquiry for ${data.studentName} is already registered (Ref: ${existing.reference_code}). Our admissions desk will reach out shortly.`,
        },
        200
      );
    }

    const referenceCode = generateReferenceCode();
    const inserted = await store.insertAdmission(data, referenceCode, ipHash);

    // Send instant email notification in the background so form response stays fast
    const notifyPromise = notifyFn({
      referenceCode: inserted.reference_code,
      createdAt: inserted.created_at,
      input: data,
    }).catch((err) => {
      console.error('[admissions:POST] Notification error:', err instanceof Error ? err.message : 'unknown');
    });
    waitUntil(notifyPromise);

    outcome = 'success';
    metric('admissions.submitted', 1, { outcome: 'success', grade: data.gradeApply });

    return jsonResponse(
      {
        ok: true,
        referenceCode: inserted.reference_code,
        createdAt: inserted.created_at,
        message: `Thank you ${data.parentName}. Inquiry registered for ${data.studentName} (${data.gradeApply}). Ref: ${inserted.reference_code}.`,
      },
      201
    );
  } catch (err) {
    if (err instanceof DatabaseNotConfiguredError) {
      outcome = 'db_unconfigured';
      console.error('[admissions:POST] DATABASE_URL is not configured');
      return jsonResponse(
        {
          ok: false,
          error: 'Admissions service is temporarily unavailable. Please call +91 98132 14335.',
        },
        503
      );
    }

    console.error('[admissions:POST] Unexpected error:', err instanceof Error ? err.message : 'unknown');
    return jsonResponse(
      {
        ok: false,
        error: 'Unable to submit your inquiry right now. Please try again or call +91 98132 14335.',
      },
      500
    );
  } finally {
    if (outcome !== 'success') {
      metric('admissions.submitted', 1, { outcome });
    }
    metric('admissions.duration_ms', performance.now() - startedAt, { outcome });
  }
}

export async function handleGetAdmissions(
  request: Request,
  storeFactory: () => AdmissionsStore = () => createNeonStore(getSql()),
  adminSecret: string | undefined = process.env.ADMIN_API_KEY
): Promise<Response> {
  if (!adminSecret || adminSecret.trim().length < 16) {
    console.error('[admissions:GET] ADMIN_API_KEY is not configured');
    return jsonResponse(
      { ok: false, error: 'Admin access is not configured on this server.' },
      503
    );
  }

  const authorized = verifyAdminToken(request.headers.get('authorization'), adminSecret);
  if (!authorized) {
    return jsonResponse({ ok: false, error: 'Unauthorized.' }, 401, {
      'WWW-Authenticate': 'Bearer realm="AJP Admissions"',
    });
  }

  try {
    const url = new URL(request.url);
    const limitParam = Number(url.searchParams.get('limit') || '50');
    const offsetParam = Number(url.searchParams.get('offset') || '0');
    const gradeParam = url.searchParams.get('grade')?.trim() || undefined;
    const format = url.searchParams.get('format')?.toLowerCase();

    const limit = Number.isFinite(limitParam) ? Math.min(Math.max(1, Math.trunc(limitParam)), 200) : 50;
    const offset = Number.isFinite(offsetParam) ? Math.max(0, Math.trunc(offsetParam)) : 0;

    if (gradeParam && !(ALLOWED_GRADES as readonly string[]).includes(gradeParam)) {
      return jsonResponse({ ok: false, error: 'Invalid grade filter.' }, 400);
    }

    const store = storeFactory();
    const { rows, total } = await store.listAdmissions({ limit, offset, grade: gradeParam });

    if (format === 'csv') {
      const headers = [
        'Reference Code',
        'Student Name',
        'Grade',
        'Parent Name',
        'Mobile Number',
        'Email',
        'Locality',
        'WhatsApp Opt-In',
        'Status',
        'Submitted At',
      ];
      const csvLines = [
        headers.map(escapeCsvCell).join(','),
        ...rows.map((r) =>
          [
            r.reference_code,
            r.student_name,
            r.grade_apply,
            r.parent_name,
            r.mobile_number,
            r.email_addr ?? '',
            r.location_area ?? '',
            r.whatsapp_opt ? 'Yes' : 'No',
            r.status,
            r.created_at,
          ]
            .map(escapeCsvCell)
            .join(',')
        ),
      ];
      return new Response(csvLines.join('\r\n'), {
        status: 200,
        headers: {
          'Content-Type': 'text/csv; charset=utf-8',
          'Content-Disposition': 'attachment; filename="ajp-admissions.csv"',
          'Cache-Control': 'no-store',
        },
      });
    }

    return jsonResponse({ ok: true, total, limit, offset, data: rows }, 200);
  } catch (err) {
    if (err instanceof DatabaseNotConfiguredError) {
      console.error('[admissions:GET] DATABASE_URL is not configured');
      return jsonResponse({ ok: false, error: 'Database is not configured.' }, 503);
    }
    console.error('[admissions:GET] Unexpected error:', err instanceof Error ? err.message : 'unknown');
    return jsonResponse({ ok: false, error: 'Failed to retrieve admissions.' }, 500);
  }
}

export async function POST(request: Request): Promise<Response> {
  return handlePostAdmission(request);
}

export async function GET(request: Request): Promise<Response> {
  return handleGetAdmissions(request);
}
