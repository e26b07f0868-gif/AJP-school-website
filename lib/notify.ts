import { metric } from '@vercel/functions';
import nodemailer from 'nodemailer';
import type { AdmissionInput } from './validation.js';

export type NotificationProvider = 'resend' | 'gmail' | 'unconfigured';

export interface NotificationPayload {
  referenceCode: string;
  createdAt: string;
  input: AdmissionInput;
}

export function getNotificationProvider(
  env: Record<string, string | undefined> = process.env
): NotificationProvider {
  if (env.RESEND_API_KEY?.trim()) return 'resend';
  if (env.GMAIL_USER?.trim() && env.GMAIL_APP_PASSWORD?.trim()) return 'gmail';
  return 'unconfigured';
}

export function escapeHtml(value: string): string {
  return value.replace(/[&<>"']/g, (ch) => {
    switch (ch) {
      case '&':
        return '&amp;';
      case '<':
        return '&lt;';
      case '>':
        return '&gt;';
      case '"':
        return '&quot;';
      case "'":
        return '&#39;';
      default:
        return ch;
    }
  });
}

export function formatIstTimestamp(isoString: string): string {
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return isoString;
  return new Intl.DateTimeFormat('en-IN', {
    timeZone: 'Asia/Kolkata',
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date) + ' IST';
}

export function buildAdmissionEmail(payload: NotificationPayload): {
  subject: string;
  text: string;
  html: string;
} {
  const { referenceCode, createdAt, input } = payload;
  const istTime = formatIstTimestamp(createdAt);
  const waText = encodeURIComponent(
    `Namaste ${input.parentName}, thank you for contacting A.J.P. Senior Secondary School, Sohna regarding ${input.studentName}'s admission (${input.gradeApply}, Ref: ${referenceCode}).`
  );
  const whatsappUrl = `https://wa.me/91${input.mobileNumber}?text=${waText}`;
  const telUrl = `tel:+91${input.mobileNumber}`;

  const subject = `New Admission Inquiry: ${input.studentName} (${input.gradeApply}) — ${referenceCode}`;

  const text = [
    'New Admission Inquiry — A.J.P. Senior Secondary School, Sohna',
    '==============================================================',
    `Reference Code : ${referenceCode}`,
    `Submitted At   : ${istTime}`,
    `Student Name   : ${input.studentName}`,
    `Class Applied  : ${input.gradeApply}`,
    `Parent Name    : ${input.parentName}`,
    `Mobile Number  : +91 ${input.mobileNumber}`,
    `Email Address  : ${input.emailAddr || 'Not provided'}`,
    `Locality       : ${input.locationArea || 'Not provided'}`,
    `WhatsApp Opt-In: ${input.whatsappOpt ? 'Yes (send prospectus)' : 'No'}`,
    '',
    `WhatsApp Link  : ${whatsappUrl}`,
  ].join('\n');

  const row = (label: string, val: string) => `
    <tr>
      <td style="padding:10px 12px;border-bottom:1px solid #e5e1d8;color:#475066;font-weight:600;width:160px;vertical-align:top;">${escapeHtml(label)}</td>
      <td style="padding:10px 12px;border-bottom:1px solid #e5e1d8;color:#141b2d;vertical-align:top;">${escapeHtml(val)}</td>
    </tr>`;

  const html = `<!DOCTYPE html>
<html lang="en">
<body style="margin:0;padding:24px;background:#f9f7f2;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;color:#141b2d;">
  <div style="max-width:600px;margin:0 auto;background:#ffffff;border:1px solid #ddd7ca;border-radius:10px;overflow:hidden;">
    <div style="background:#14213d;color:#ffffff;padding:22px 24px;">
      <div style="font-size:12px;letter-spacing:0.06em;color:#ebb244;font-weight:600;margin-bottom:6px;">A.J.P. SENIOR SECONDARY SCHOOL, SOHNA</div>
      <h1 style="margin:0;font-size:22px;line-height:1.25;font-weight:600;">New Admission Inquiry</h1>
      <div style="margin-top:6px;font-size:14px;color:#c2cadb;">Reference: <strong style="color:#ffffff;">${escapeHtml(referenceCode)}</strong> · ${escapeHtml(istTime)}</div>
    </div>
    <div style="padding:20px 24px;">
      <table role="presentation" style="width:100%;border-collapse:collapse;font-size:14px;">
        ${row('Student Name', input.studentName)}
        ${row('Class Seeking', input.gradeApply)}
        ${row('Parent / Guardian', input.parentName)}
        ${row('Mobile Number', `+91 ${input.mobileNumber}`)}
        ${row('Email Address', input.emailAddr || 'Not provided')}
        ${row('Locality / Area', input.locationArea || 'Not provided')}
        ${row('WhatsApp Brochure', input.whatsappOpt ? 'Requested (Yes)' : 'No')}
      </table>
      <div style="margin-top:24px;">
        <a href="${escapeHtml(telUrl)}" style="display:inline-block;padding:11px 18px;background:#14213d;color:#ffffff;text-decoration:none;border-radius:6px;font-weight:600;font-size:14px;margin-right:10px;">Call Parent</a>
        <a href="${escapeHtml(whatsappUrl)}" style="display:inline-block;padding:11px 18px;background:#ebb244;color:#101728;text-decoration:none;border-radius:6px;font-weight:600;font-size:14px;">Message on WhatsApp</a>
      </div>
    </div>
  </div>
</body>
</html>`;

  return { subject, text, html };
}

/**
 * Sends an admission alert email via Resend (preferred) or Gmail SMTP.
 * Never throws so inquiry persistence is never disrupted by email outages.
 */
export async function sendAdmissionNotification(
  payload: NotificationPayload,
  env: Record<string, string | undefined> = process.env
): Promise<{ sent: boolean; provider: NotificationProvider }> {
  const provider = getNotificationProvider(env);
  if (provider === 'unconfigured') {
    return { sent: false, provider };
  }

  const toEmail = env.NOTIFY_EMAIL?.trim() || 'ajpgroupschool@gmail.com';
  const email = buildAdmissionEmail(payload);

  try {
    if (provider === 'resend') {
      const apiKey = env.RESEND_API_KEY!.trim();
      const fromEmail =
        env.RESEND_FROM?.trim() || 'A.J.P. School Admissions <onboarding@resend.dev>';

      const res = await fetch('https://api.resend.com/emails', {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${apiKey}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          from: fromEmail,
          to: [toEmail],
          reply_to: payload.input.emailAddr || undefined,
          subject: email.subject,
          text: email.text,
          html: email.html,
        }),
      });

      if (!res.ok) {
        const errText = await res.text().catch(() => '');
        console.error('[notify:resend] Failed with status', res.status, errText.slice(0, 200));
        metric('admissions.email_sent', 1, { provider: 'resend', outcome: 'error' });
        return { sent: false, provider };
      }

      metric('admissions.email_sent', 1, { provider: 'resend', outcome: 'success' });
      return { sent: true, provider };
    }

    // Gmail SMTP using App Password (never account password)
    const gmailUser = env.GMAIL_USER!.trim();
    const gmailPass = env.GMAIL_APP_PASSWORD!.trim();
    const transporter = nodemailer.createTransport({
      service: 'gmail',
      auth: { user: gmailUser, pass: gmailPass },
    });

    await transporter.sendMail({
      from: `"A.J.P. School Admissions" <${gmailUser}>`,
      to: toEmail,
      replyTo: payload.input.emailAddr || undefined,
      subject: email.subject,
      text: email.text,
      html: email.html,
    });

    metric('admissions.email_sent', 1, { provider: 'gmail', outcome: 'success' });
    return { sent: true, provider };
  } catch (err) {
    console.error(
      `[notify:${provider}] Unexpected error:`,
      err instanceof Error ? err.message : 'unknown'
    );
    metric('admissions.email_sent', 1, { provider, outcome: 'error' });
    return { sent: false, provider };
  }
}
