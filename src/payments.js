// ARASH CORE payment gateway adapters.
// Call only from the Worker after loading the order and amount from D1.

const ZARINPAL_API = "https://payment.zarinpal.com/pg/v4/payment";
const ZARINPAL_PAY = "https://payment.zarinpal.com/pg/StartPay";
const ZIBAL_API = "https://gateway.zibal.ir/v1";
const ZIBAL_PAY = "https://gateway.zibal.ir/start";

function toRial(amountToman) {
  if (!Number.isSafeInteger(amountToman) || amountToman < 1000) {
    throw new Error("مبلغ سفارش باید عدد صحیح و حداقل ۱۰۰۰ تومان باشد.");
  }
  const rial = amountToman * 10;
  if (!Number.isSafeInteger(rial)) throw new Error("مبلغ سفارش بیش از حد مجاز است.");
  return rial;
}

async function readJson(response) {
  const data = await response.json().catch(() => null);
  if (!response.ok || !data || typeof data !== "object") {
    throw new Error("پاسخ معتبر از درگاه پرداخت دریافت نشد.");
  }
  return data;
}

export async function createGatewayPayment({
  gateway, amountToman, orderId, callbackUrl, description, env
}) {
  const amount = toRial(amountToman);
  if (!orderId || !callbackUrl) throw new Error("اطلاعات سفارش یا نشانی بازگشت ناقص است.");

  if (gateway === "zarinpal") {
    if (!env.ZARINPAL_MERCHANT_ID) throw new Error("کلید درگاه زرین‌پال در سرور تنظیم نشده است.");
    const response = await fetch(ZARINPAL_API + "/request.json", {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "application/json" },
      body: JSON.stringify({
        merchant_id: env.ZARINPAL_MERCHANT_ID,
        amount,
        currency: "IRR",
        description: String(description || "خرید اعتبار ARASH AI").slice(0, 255),
        callback_url: callbackUrl,
        metadata: { order_id: orderId }
      })
    });
    const data = await readJson(response);
    if (data.data?.code !== 100 || !data.data?.authority) {
      throw new Error(data.errors?.[0]?.message || data.errors?.message || "درگاه زرین‌پال درخواست پرداخت را نپذیرفت.");
    }
    const authority = String(data.data.authority);
    return {
      gateway,
      gatewayToken: authority,
      redirectUrl: ZARINPAL_PAY + "/" + encodeURIComponent(authority)
    };
  }

  if (gateway === "zibal") {
    if (!env.ZIBAL_MERCHANT) throw new Error("کلید درگاه زیبال در سرور تنظیم نشده است.");
    const response = await fetch(ZIBAL_API + "/request", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        merchant: env.ZIBAL_MERCHANT,
        amount,
        callbackUrl,
        description: String(description || "خرید اعتبار ARASH AI").slice(0, 255),
        orderId
      })
    });
    const data = await readJson(response);
    if (data.result !== 100 || !data.trackId) {
      throw new Error(data.message || "درگاه زیبال درخواست پرداخت را نپذیرفت.");
    }
    const trackId = String(data.trackId);
    return {
      gateway,
      gatewayToken: trackId,
      redirectUrl: ZIBAL_PAY + "/" + encodeURIComponent(trackId)
    };
  }

  throw new Error("درگاه انتخاب‌شده پشتیبانی نمی‌شود.");
}

export async function verifyGatewayPayment({ gateway, amountToman, gatewayToken, env }) {
  const amount = toRial(amountToman);
  if (!gatewayToken) throw new Error("شناسه پرداخت درگاه موجود نیست.");

  if (gateway === "zarinpal") {
    if (!env.ZARINPAL_MERCHANT_ID) throw new Error("کلید درگاه زرین‌پال در سرور تنظیم نشده است.");
    const response = await fetch(ZARINPAL_API + "/verify.json", {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "application/json" },
      body: JSON.stringify({
        merchant_id: env.ZARINPAL_MERCHANT_ID,
        amount,
        authority: gatewayToken
      })
    });
    const data = await readJson(response);
    const code = data.data?.code;
    return {
      verified: code === 100 || code === 101,
      alreadyVerified: code === 101,
      reference: data.data?.ref_id ? String(data.data.ref_id) : null,
      amountRial: amount,
      gatewayCode: code ?? null
    };
  }

  if (gateway === "zibal") {
    if (!env.ZIBAL_MERCHANT) throw new Error("کلید درگاه زیبال در سرور تنظیم نشده است.");
    if (!/^\\d+$/.test(String(gatewayToken)) || !Number.isSafeInteger(Number(gatewayToken))) {
      throw new Error("شناسه پرداخت زیبال معتبر نیست.");
    }
    const response = await fetch(ZIBAL_API + "/verify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        merchant: env.ZIBAL_MERCHANT,
        trackId: Number(gatewayToken)
      })
    });
    const data = await readJson(response);
    const code = data.result;
    const returnedAmount = Number(data.amount);
    return {
      verified: (code === 100 || code === 201) && returnedAmount === amount,
      alreadyVerified: code === 201,
      reference: data.refNumber ? String(data.refNumber) :
        data.refnumber ? String(data.refnumber) : gatewayToken,
      amountRial: Number.isFinite(returnedAmount) ? returnedAmount : null,
      gatewayCode: code ?? null
    };
  }

  throw new Error("درگاه انتخاب‌شده پشتیبانی نمی‌شود.");
}
