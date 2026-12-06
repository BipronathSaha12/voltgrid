import { orderService } from '../services/order.service';

const escapeHtml = (value) =>
  String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');

const formatUsd = (amount) => {
  const num = Number.parseFloat(amount || 0);
  return Number.isFinite(num) ? `$${num.toFixed(2)}` : '$0.00';
};

/**
 * Builds a self-contained HTML Payment Slip for printing or saving offline.
 */
export function buildPaymentSlipHtml(order) {
  const shortId = String(order.id || '').slice(0, 8).toUpperCase();
  const statusLabel =
    order.payment_status === 'Paid'
      ? 'PAYMENT COMPLETED'
      : String(order.payment_status || 'PENDING').toUpperCase();
  const isPaid = order.payment_status === 'Paid';
  const isErrorState =
    order.payment_status === 'Failed' || order.payment_status === 'Oversold Needs Refund';
  const statusBg = isPaid
    ? '#dcfce7'
    : order.payment_status === 'Refunded'
      ? '#e0e7ff'
      : order.payment_status === 'Expired'
        ? '#f1f5f9'
        : isErrorState
          ? '#fee2e2'
          : '#fef3c7';
  const statusFg = isPaid
    ? '#166534'
    : order.payment_status === 'Refunded'
      ? '#3730a3'
      : order.payment_status === 'Expired'
        ? '#475569'
        : isErrorState
          ? '#991b1b'
          : '#92400e';

  const itemsRows = (order.items || [])
    .map(
      (item) => `
      <tr>
        <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;font-weight:600;color:#0f172a;">
          ${escapeHtml(item.product_name)}
        </td>
        <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;text-align:center;font-family:monospace;color:#334155;">
          ${escapeHtml(item.quantity)}
        </td>
        <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;text-align:right;font-family:monospace;color:#334155;">
          ${escapeHtml(formatUsd(item.unit_price))}
        </td>
        <td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;text-align:right;font-family:monospace;font-weight:700;color:#0f172a;">
          ${escapeHtml(formatUsd(item.subtotal))}
        </td>
      </tr>`
    )
    .join('');

  const createdStr = order.created_at ? new Date(order.created_at).toLocaleString() : 'N/A';
  const paymentRef = order.payment_reference || order.stripe_checkout_session_id || 'Pending Authorization';

  return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>VoltGrid Payment Slip - #${escapeHtml(shortId)}</title>
  <style>
    * { box-sizing: border-box; }
    body {
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      background: #f8fafc;
      color: #0f172a;
      margin: 0;
      padding: 32px 16px;
    }
    .slip {
      max-width: 720px;
      margin: 0 auto;
      background: #ffffff;
      border: 1px solid #cbd5e1;
      border-radius: 12px;
      padding: 32px;
    }
    .header {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      border-bottom: 2px solid #0f172a;
      padding-bottom: 20px;
      margin-bottom: 24px;
      gap: 16px;
    }
    .brand { font-size: 20px; font-weight: 800; letter-spacing: -0.02em; }
    .subbrand { font-size: 11px; text-transform: uppercase; letter-spacing: 0.14em; color: #475569; font-family: monospace; margin-top: 2px; }
    .badge {
      display: inline-block;
      padding: 6px 12px;
      border-radius: 9999px;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.06em;
      background: ${statusBg};
      color: ${statusFg};
    }
    .grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 20px;
      margin-bottom: 24px;
      font-size: 13px;
    }
    .box {
      background: #f8fafc;
      border: 1px solid #e2e8f0;
      border-radius: 8px;
      padding: 14px 16px;
    }
    .box-title {
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: #475569;
      margin-bottom: 8px;
    }
    .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }
    table { width: 100%; border-collapse: collapse; margin-bottom: 20px; font-size: 13px; }
    th {
      text-align: left;
      padding: 10px 12px;
      background: #f1f5f9;
      color: #334155;
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      border-bottom: 1px solid #cbd5e1;
    }
    .total-row {
      display: flex;
      justify-content: flex-end;
      align-items: center;
      gap: 24px;
      padding-top: 16px;
      border-top: 2px solid #0f172a;
    }
    .footer-note {
      margin-top: 28px;
      padding-top: 16px;
      border-top: 1px solid #e2e8f0;
      font-size: 11px;
      color: #475569;
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 8px;
    }
    @media print {
      body { background: #ffffff; padding: 0; }
      .slip { border: none; padding: 0; }
    }
  </style>
</head>
<body>
  <div class="slip">
    <div class="header">
      <div>
        <div class="brand">VoltGrid Hardware Systems</div>
        <div class="subbrand">Official Payment Slip &amp; Order Receipt</div>
      </div>
      <div style="text-align:right;">
        <span class="badge">${escapeHtml(statusLabel)}</span>
        <div class="mono" style="font-size:12px;color:#334155;margin-top:8px;">Order #${escapeHtml(shortId)}</div>
      </div>
    </div>

    <div class="grid">
      <div class="box">
        <div class="box-title">Recipient &amp; Dispatch</div>
        <div style="font-weight:700;color:#0f172a;">${escapeHtml(order.full_name)}</div>
        <div style="color:#334155;margin-top:4px;">${escapeHtml(order.address)}</div>
        <div style="color:#334155;">${escapeHtml(order.city)}, ${escapeHtml(order.postal_code)}</div>
        <div class="mono" style="color:#334155;margin-top:4px;">Tel: ${escapeHtml(order.phone)}</div>
      </div>
      <div class="box">
        <div class="box-title">Payment Audit Metadata</div>
        <div style="color:#334155;"><strong>Order UUID:</strong> <span class="mono" style="font-size:11px;">${escapeHtml(order.id)}</span></div>
        <div style="color:#334155;margin-top:4px;"><strong>Date:</strong> ${escapeHtml(createdStr)}</div>
        <div style="color:#334155;margin-top:4px;"><strong>Method:</strong> Stripe Hosted Checkout</div>
        <div style="color:#334155;margin-top:4px;word-break:break-all;"><strong>Reference:</strong> <span class="mono" style="font-size:11px;">${escapeHtml(paymentRef)}</span></div>
      </div>
    </div>

    <table>
      <thead>
        <tr>
          <th>Hardware Item</th>
          <th style="text-align:center;">Qty</th>
          <th style="text-align:right;">Unit Price</th>
          <th style="text-align:right;">Subtotal</th>
        </tr>
      </thead>
      <tbody>
        ${itemsRows}
      </tbody>
    </table>

    <div class="total-row">
      <span style="font-size:13px;font-weight:700;color:#334155;text-transform:uppercase;letter-spacing:0.06em;">Total Paid (USD)</span>
      <span class="mono" style="font-size:22px;font-weight:800;color:#0f172a;">${escapeHtml(formatUsd(order.total_amount))}</span>
    </div>

    <div class="footer-note">
      <span>VoltGrid Systems Inc. &bull; 2-Year Hardware Warranty</span>
      <span>Support: support@voltgrid.store</span>
    </div>
  </div>
</body>
</html>`;
}

/**
 * Triggers browser file download for an order's HTML payment slip and persists
 * the download timestamp in the backend if the order is paid.
 */
export async function downloadPaymentSlip(order, onRecorded) {
  const shortId = String(order.id || 'order').slice(0, 8);
  const html = buildPaymentSlipHtml(order);
  const blob = new Blob([html], { type: 'text/html;charset=utf-8' });
  const url = URL.createObjectURL(blob);

  const link = document.createElement('a');
  link.href = url;
  link.download = `voltgrid-payment-slip-${shortId}.html`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);

  if (order.payment_status === 'Paid') {
    try {
      const res = await orderService.recordSlipDownload(order.id);
      if (res?.order && typeof onRecorded === 'function') {
        onRecorded(res.order);
      }
      return res?.order || order;
    } catch (err) {
      console.error('Failed to record payment slip download timestamp:', err);
    }
  }
  return order;
}

/**
 * Opens an isolated printable iframe for a single order payment slip so users
 * can print cleanly from multi-order lists like Cart History.
 */
export function printOrderPaymentSlip(order) {
  const html = buildPaymentSlipHtml(order);
  const iframe = document.createElement('iframe');
  iframe.style.position = 'fixed';
  iframe.style.right = '0';
  iframe.style.bottom = '0';
  iframe.style.width = '0';
  iframe.style.height = '0';
  iframe.style.border = '0';
  iframe.setAttribute('aria-hidden', 'true');
  document.body.appendChild(iframe);

  const doc = iframe.contentWindow?.document;
  if (!doc) {
    document.body.removeChild(iframe);
    window.print();
    return;
  }

  doc.open();
  doc.write(html);
  doc.close();

  const cleanup = () => {
    window.setTimeout(() => {
      if (iframe.parentNode) {
        iframe.parentNode.removeChild(iframe);
      }
    }, 500);
  };

  iframe.contentWindow.onafterprint = cleanup;
  window.setTimeout(() => {
    try {
      iframe.contentWindow.focus();
      iframe.contentWindow.print();
    } catch {
      window.print();
    }
    window.setTimeout(cleanup, 2000);
  }, 150);
}
