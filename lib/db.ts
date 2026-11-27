import { neon, type NeonQueryFunction } from '@neondatabase/serverless';

export class DatabaseNotConfiguredError extends Error {
  constructor() {
    super('Database connection is not configured.');
    this.name = 'DatabaseNotConfiguredError';
  }
}

export type SqlClient = NeonQueryFunction<false, false>;

let cachedSql: SqlClient | null = null;
let cachedUrl: string | null = null;
let schemaReadyPromise: Promise<void> | null = null;

/**
 * Lazily initializes the Neon serverless SQL client.
 * Safe at build time when DATABASE_URL is not yet present.
 */
export function getSql(): SqlClient {
  const url = process.env.DATABASE_URL?.trim();
  if (!url) {
    throw new DatabaseNotConfiguredError();
  }
  if (!cachedSql || cachedUrl !== url) {
    cachedSql = neon(url);
    cachedUrl = url;
    schemaReadyPromise = null;
  }
  return cachedSql;
}

/**
 * Idempotently ensures required tables and indexes exist.
 * Memoized per warm Fluid Compute instance so it runs only once per cold start.
 */
export async function ensureSchema(sql: SqlClient): Promise<void> {
  if (!schemaReadyPromise) {
    schemaReadyPromise = (async () => {
      await sql`
        CREATE TABLE IF NOT EXISTS admissions (
          id SERIAL PRIMARY KEY,
          reference_code TEXT NOT NULL UNIQUE,
          student_name TEXT NOT NULL,
          grade_apply TEXT NOT NULL,
          parent_name TEXT NOT NULL,
          mobile_number TEXT NOT NULL,
          email_addr TEXT,
          location_area TEXT,
          whatsapp_opt BOOLEAN NOT NULL DEFAULT TRUE,
          status TEXT NOT NULL DEFAULT 'new',
          ip_hash TEXT NOT NULL,
          created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
      `;

      await sql`
        CREATE INDEX IF NOT EXISTS idx_admissions_created_at
        ON admissions (created_at DESC)
      `;

      await sql`
        CREATE INDEX IF NOT EXISTS idx_admissions_dedup
        ON admissions (mobile_number, lower(student_name), created_at DESC)
      `;

      await sql`
        CREATE TABLE IF NOT EXISTS rate_limits (
          id SERIAL PRIMARY KEY,
          ip_hash TEXT NOT NULL,
          endpoint TEXT NOT NULL,
          created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
      `;

      await sql`
        CREATE INDEX IF NOT EXISTS idx_rate_limits_lookup
        ON rate_limits (ip_hash, endpoint, created_at DESC)
      `;
    })().catch((err) => {
      // Allow retry on the next invocation if initialization failed transiently
      schemaReadyPromise = null;
      throw err;
    });
  }
  await schemaReadyPromise;
}
