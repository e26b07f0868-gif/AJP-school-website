import { DatabaseNotConfiguredError, getSql } from '../lib/db.js';
import { getNotificationProvider } from '../lib/notify.js';
import { jsonResponse } from '../lib/security.js';

export async function GET(): Promise<Response> {
  const timestamp = new Date().toISOString();
  const notifications = getNotificationProvider();

  try {
    const sql = getSql();
    await sql`SELECT 1 AS ok`;
    return jsonResponse(
      {
        ok: true,
        service: 'ajp-school-api',
        database: 'connected',
        notifications,
        timestamp,
      },
      200
    );
  } catch (err) {
    if (err instanceof DatabaseNotConfiguredError) {
      return jsonResponse(
        {
          ok: true,
          service: 'ajp-school-api',
          database: 'unconfigured',
          notifications,
          timestamp,
        },
        200
      );
    }

    console.error('[health:GET] Database check failed:', err instanceof Error ? err.message : 'unknown');
    return jsonResponse(
      {
        ok: false,
        service: 'ajp-school-api',
        database: 'error',
        notifications,
        timestamp,
      },
      503
    );
  }
}
