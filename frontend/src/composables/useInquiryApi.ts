import { ref } from 'vue';
import type { InterestAreaOption } from '@/data/siteContent';
import { useSiteContent } from '@/composables/useSiteContent';

export interface InquiryFormPayload {
  full_name: string;
  company: string;
  work_email: string;
  phone: string;
  interest_area: InterestAreaOption;
  message: string;
  website_url: string;
}

export interface InquirySuccessResult {
  referenceId: string;
  requestId: string;
  emailMode: 'live' | 'dry_run';
  message: string;
}

export interface InquirySubmitOutcome {
  ok: boolean;
  data?: InquirySuccessResult;
  errorMessage?: string;
  fieldErrors?: Record<string, string>;
  rateLimited?: boolean;
  retryAfterSeconds?: number;
  staticFallback?: boolean;
  mailtoHref?: string;
}

function getApiBaseUrl(): string {
  const raw = (import.meta.env.VITE_API_BASE_URL || '').trim();
  return raw.replace(/\/+$/, '');
}

export function isLikelyStaticPreview(): boolean {
  if (import.meta.env.VITE_STATIC_PREVIEW === 'true') {
    return true;
  }
  const apiBase = getApiBaseUrl();
  if (apiBase) {
    return false;
  }
  if (typeof window === 'undefined') {
    return false;
  }
  const host = window.location.hostname.toLowerCase();
  return host.endsWith('github.io') || window.location.protocol === 'file:';
}

export function buildExecutiveMailtoHref(payload: InquiryFormPayload): string {
  const { company } = useSiteContent();
  const subject = `[Taikisha India IoT] ${payload.interest_area} Inquiry — ${payload.company || 'Executive Connect'}`;
  const lines = [
    'Hello Taikisha India IoT Team,',
    '',
    `Name: ${payload.full_name}`,
    `Company: ${payload.company}`,
    `Work Email: ${payload.work_email}`,
    `Phone: ${payload.phone || 'Not provided'}`,
    `Interest Area: ${payload.interest_area}`,
    '',
    'Message:',
    payload.message,
  ];
  const params = new URLSearchParams({
    subject,
    body: lines.join('\n'),
  });
  return `mailto:${company.value.contactEmail}?${params.toString()}`;
}

export function useInquiryApi() {
  const isSubmitting = ref(false);
  const staticModeDetected = ref(isLikelyStaticPreview());

  async function submitInquiry(payload: InquiryFormPayload): Promise<InquirySubmitOutcome> {
    isSubmitting.value = true;
    const mailtoHref = buildExecutiveMailtoHref(payload);

    // If explicitly running on static GitHub Pages without a configured cloud API origin
    if (isLikelyStaticPreview()) {
      staticModeDetected.value = true;
      isSubmitting.value = false;
      return {
        ok: false,
        staticFallback: true,
        mailtoHref,
        errorMessage:
          'This static GitHub Pages preview has no live email backend attached. You can send your pre-filled inquiry directly via your corporate email client.',
      };
    }

    const endpoint = `${getApiBaseUrl()}/api/contact`;

    try {
      const controller = new AbortController();
      const timeoutId = window.setTimeout(() => controller.abort(), 14000);

      const response = await fetch(endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
        },
        body: JSON.stringify({
          name: payload.full_name.trim(),
          company: payload.company.trim(),
          email: payload.work_email.trim(),
          phone: payload.phone.trim() || null,
          interest: payload.interest_area,
          message: payload.message.trim(),
          website: payload.website_url || '',
        }),
        signal: controller.signal,
      });

      window.clearTimeout(timeoutId);

      const contentType = response.headers.get('content-type') || '';
      const isJson = contentType.includes('application/json');
      const body = isJson ? await response.json().catch(() => null) : null;

      if (response.ok && body && body.reference_id) {
        return {
          ok: true,
          data: {
            referenceId: String(body.reference_id),
            requestId: String(body.request_id || response.headers.get('x-request-id') || ''),
            emailMode: body.email_mode === 'live' ? 'live' : 'dry_run',
            message: String(body.message || 'Your inquiry has been logged successfully.'),
          },
        };
      }

      if (response.status === 422 && body && Array.isArray(body.errors)) {
        const aliasMap: Record<string, string> = {
          name: 'full_name',
          email: 'work_email',
          organization: 'company',
          interest: 'interest_area',
          topic: 'interest_area',
          product_interest: 'interest_area',
        };
        const fieldErrors: Record<string, string> = {};
        for (const err of body.errors as Array<{ field?: string; message?: string }>) {
          if (err.field && err.message) {
            const mappedKey = aliasMap[err.field] || err.field;
            fieldErrors[mappedKey] = err.message;
          }
        }
        return {
          ok: false,
          fieldErrors,
          errorMessage: body.detail || 'Please check the highlighted form fields.',
        };
      }

      if (response.status === 429) {
        const retryHeader = Number(response.headers.get('retry-after') || body?.retry_after_seconds || 60);
        return {
          ok: false,
          rateLimited: true,
          retryAfterSeconds: Number.isFinite(retryHeader) ? retryHeader : 60,
          errorMessage:
            body?.detail ||
            'Submission limit reached for this network. Please wait a moment or email us directly.',
          mailtoHref,
        };
      }

      if (response.status === 404 || response.status === 405 || !isJson) {
        staticModeDetected.value = true;
        return {
          ok: false,
          staticFallback: true,
          mailtoHref,
          errorMessage:
            'The live inquiry API is not reachable from this host. Use the direct executive email button below to send your pre-filled inquiry.',
        };
      }

      return {
        ok: false,
        errorMessage:
          body?.detail ||
          'We could not process your inquiry right now. Please try again or reach us via email.',
        mailtoHref,
      };
    } catch {
      return {
        ok: false,
        staticFallback: true,
        mailtoHref,
        errorMessage:
          'Unable to reach the inquiry service right now. You can send your pre-filled details immediately via email.',
      };
    } finally {
      isSubmitting.value = false;
    }
  }

  return {
    isSubmitting,
    staticModeDetected,
    submitInquiry,
    buildExecutiveMailtoHref,
  };
}
