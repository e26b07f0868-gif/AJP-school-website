import crypto from 'node:crypto';
import { z } from 'zod';

export const ALLOWED_GRADES = [
  'Pre-Nursery / Nursery',
  'Kindergarten (KG)',
  'Class 1 to 5',
  'Class 6 to 8',
  'Class 9 or 10',
  'Class 11 Science (Non-Med)',
  'Class 11 Science (Medical)',
  'Class 11 Commerce',
  'Class 11 Humanities',
] as const;

export type AllowedGrade = (typeof ALLOWED_GRADES)[number];

/**
 * Collapses whitespace and strips ASCII control characters to prevent log/header injection.
 */
export function cleanText(value: string): string {
  return value.replace(/[\u0000-\u001F\u007F]/g, '').replace(/\s+/g, ' ').trim();
}

/**
 * Normalizes an Indian mobile number (accepts optional +91 / 91 prefix, spaces, or dashes)
 * into a 10-digit string.
 */
export function normalizeMobile(raw: string): string {
  const digits = raw.replace(/\D/g, '');
  if (digits.length === 12 && digits.startsWith('91')) {
    return digits.slice(2);
  }
  if (digits.length === 11 && digits.startsWith('0')) {
    return digits.slice(1);
  }
  return digits;
}

export const admissionSchema = z.object({
  studentName: z
    .string({ required_error: "Student's full name is required." })
    .transform(cleanText)
    .pipe(
      z
        .string()
        .min(2, "Student's full name must be at least 2 characters.")
        .max(100, "Student's full name is too long.")
    ),
  gradeApply: z.enum(ALLOWED_GRADES, {
    errorMap: () => ({ message: 'Please select a valid class/grade.' }),
  }),
  parentName: z
    .string({ required_error: 'Parent or guardian name is required.' })
    .transform(cleanText)
    .pipe(
      z
        .string()
        .min(2, 'Parent/guardian name must be at least 2 characters.')
        .max(100, 'Parent/guardian name is too long.')
    ),
  mobileNumber: z
    .string({ required_error: 'Mobile number is required.' })
    .transform(normalizeMobile)
    .pipe(
      z
        .string()
        .regex(/^[0-9]{10}$/, 'Please enter a valid 10-digit mobile number.')
    ),
  emailAddr: z
    .string()
    .optional()
    .default('')
    .transform((v) => cleanText(v).toLowerCase())
    .pipe(
      z
        .string()
        .max(150, 'Email address is too long.')
        .refine((v) => v === '' || /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v), {
          message: 'Please enter a valid email address.',
        })
    )
    .transform((v) => (v === '' ? null : v)),
  locationArea: z
    .string()
    .optional()
    .default('')
    .transform(cleanText)
    .pipe(z.string().max(150, 'Locality/area is too long.'))
    .transform((v) => (v === '' ? null : v)),
  whatsappOpt: z.boolean().optional().default(true),
  // Honeypot field — legitimate users never fill this
  website: z.string().optional().default(''),
});

export type AdmissionInput = z.infer<typeof admissionSchema>;

/**
 * Generates a unique, human-readable reference code like AJP-2026-4F9A1C.
 */
export function generateReferenceCode(): string {
  const token = crypto.randomBytes(3).toString('hex').toUpperCase();
  return `AJP-2026-${token}`;
}

/**
 * Constant-time Bearer token verification using SHA-256 digests so
 * neither token length nor content leaks via timing side channels.
 */
export function verifyAdminToken(
  authHeader: string | null,
  expectedSecret: string | undefined
): boolean {
  if (!authHeader || !expectedSecret) return false;
  const match = /^Bearer\s+(.+)$/i.exec(authHeader.trim());
  if (!match?.[1]) return false;

  const providedHash = crypto.createHash('sha256').update(match[1]).digest();
  const expectedHash = crypto.createHash('sha256').update(expectedSecret).digest();
  return crypto.timingSafeEqual(providedHash, expectedHash);
}

/**
 * Formats a CSV cell safely (RFC 4180 + spreadsheet formula-injection protection).
 */
export function escapeCsvCell(value: unknown): string {
  const raw = value === null || value === undefined ? '' : String(value);
  const safe = /^[=+\-@\t\r]/.test(raw) ? `'${raw}` : raw;
  if (/[",\r\n]/.test(safe)) {
    return `"${safe.replace(/"/g, '""')}"`;
  }
  return safe;
}
