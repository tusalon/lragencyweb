// Función de Supabase «pago-lragency»: crea el cobro en Stripe al momento para lragencyweb.com/pagar.
// Mismo modelo que «pago-lilly» de lillyreyes.com.
// Cobra en el mismo Stripe de Lilly (decisión de Raudael, 19 dic): usa el mismo secreto STRIPE_KEY_LILLY
// que «pago-lilly», en el mismo proyecto de Supabase. La clave vive en ese secreto, nunca aquí.
// Al publicarla, «Verify JWT» debe ir apagado: la web la llama sin sesión, como en lillyreyes.com.
// Los precios están aquí (no en la web) para que nadie pueda cambiarlos desde el navegador.
// Duplican PRECIO de scripts/generar.py; si cambia un precio, cambiarlo en los dos sitios.

const PLANES: Record<string, [string, number]> = {
  essential: ["Essential", 600],
  professional: ["Professional", 800],
  premium: ["Premium", 1000],
};
const MEJORAS: Record<string, [string, number]> = {
  "essential-professional": ["Essential → Professional", 200],
  "professional-premium": ["Professional → Premium", 200],
  "essential-premium": ["Essential → Premium", 400],
};
// Versiones del contrato que se aceptan en /pagar (lragencyweb.com/contrato/vN/). La vigente es CONTRATO en generar.py;
// se siguen aceptando las anteriores para quien tenga la página vieja abierta. Se registra la versión que vio la clienta.
const CONTRATOS = ["v1", "v2"];
// «¿Cómo nos conociste?» de la página de pagos; queda en el pago de Stripe para premiar las recomendaciones.
const CONOCIO: Record<string, string> = {
  recomendacion: "Recomendación", instagram: "Instagram", facebook: "Facebook", tiktok: "TikTok", google: "Google", otro: "Otro",
};
const ORIGENES = ["https://lragencyweb.com", "https://www.lragencyweb.com", "http://localhost:8322"];

Deno.serve(async (req) => {
  const origen = req.headers.get("origin") ?? "";
  const base = ORIGENES.includes(origen) ? origen : ORIGENES[0];
  const cors = {
    "Access-Control-Allow-Origin": base,
    "Access-Control-Allow-Headers": "content-type",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
  };
  const json = (b: unknown, status = 200) =>
    new Response(JSON.stringify(b), { status, headers: { ...cors, "Content-Type": "application/json" } });

  if (req.method === "OPTIONS") return new Response(null, { headers: cors });
  if (req.method !== "POST") return json({ error: "Método no permitido" }, 405);

  let d: { concepto?: string; idioma?: string; monto?: number; nombre?: string; negocio?: string; contrato?: string; permiso?: boolean; conocio?: string; recomienda?: string } = {};
  try { d = await req.json(); } catch { /* cuerpo inválido */ }
  const en = d.idioma === "en";
  const T = (es: string, ing: string) => (en ? ing : es);
  const usd = (n: number) => `$${n.toLocaleString("en-US")} USD`;
  const c = String(d.concepto ?? "");

  let nombre = "", descripcion = "", dolares = 0;
  const m = c.match(/^([a-z]+)-(anticipo|final)$/);
  if (m && PLANES[m[1]]) {
    const [n, total] = PLANES[m[1]];
    dolares = total / 2;
    if (m[2] === "anticipo") {
      nombre = T(`Web ${n} · anticipo 50 %`, `${n} website · 50% deposit`);
      descripcion = T(`Total del plan: ${usd(total)}. El 50 % restante se paga antes de publicar.`,
                      `Plan total: ${usd(total)}. The other 50% is paid before launch.`);
    } else {
      nombre = T(`Web ${n} · pago final 50 %`, `${n} website · final 50%`);
      descripcion = T(`Total del plan: ${usd(total)}. Segundo y último pago.`,
                      `Plan total: ${usd(total)}. Second and final payment.`);
    }
  } else if (MEJORAS[c]) {
    const [n, precio] = MEJORAS[c];
    dolares = precio;
    nombre = T(`Mejora de plan · ${n}`, `Plan upgrade · ${n}`);
  } else if (c === "otro") {
    const monto = Math.round(Number(d.monto));
    if (!(monto >= 1 && monto <= 10000)) return json({ error: "Monto no válido" }, 400);
    dolares = monto;
    nombre = T("Pago acordado · LR Agency", "Agreed payment · LR Agency");
  } else {
    return json({ error: "Concepto no encontrado" }, 400);
  }

  // Aceptación del contrato: obligatoria, queda guardada en el pago de Stripe.
  const limpio = (t: unknown) => String(t ?? "").replace(/\s+/g, " ").trim().slice(0, 100);
  const cliente = limpio(d.nombre), negocio = limpio(d.negocio);
  const CONTRATO = String(d.contrato ?? "");
  if (!CONTRATOS.includes(CONTRATO) || !cliente) return json({ error: "Falta aceptar el contrato" }, 400);
  const permiso = d.permiso === true ? "sí" : "no";
  const aceptado = new Date().toISOString();
  const enlaceContrato = `lragencyweb.com/contrato/${CONTRATO}/`;
  const registro: Record<string, string> = {
    concepto: c, contrato: CONTRATO, contrato_aceptado: aceptado,
    nombre: cliente, negocio: negocio || "—", permiso_grabacion: permiso,
  };

  const conocio = String(d.conocio ?? "");
  if (Object.hasOwn(CONOCIO, conocio)) {
    registro.como_conocio = CONOCIO[conocio];
    const quien = conocio === "recomendacion" ? limpio(d.recomienda).slice(0, 60) : "";
    if (quien) registro.recomendado_por = quien;
  }

  const pagina = en ? "/en/pay/" : "/pagar/";
  const p = new URLSearchParams({
    mode: "payment",
    locale: en ? "en" : "es",
    customer_creation: "always",
    "phone_number_collection[enabled]": "true",
    "line_items[0][quantity]": "1",
    "line_items[0][price_data][currency]": "usd",
    "line_items[0][price_data][unit_amount]": String(dolares * 100),
    "line_items[0][price_data][product_data][name]": nombre,
    success_url: `${base}${pagina}?pago=ok`,
    cancel_url: `${base}${pagina}`,
  });
  if (descripcion) p.set("line_items[0][price_data][product_data][description]", descripcion);
  for (const [k, v] of Object.entries(registro)) {
    p.set(`metadata[${k}]`, v);
    p.set(`payment_intent_data[metadata][${k}]`, v);
  }
  // Va en el recibo que Stripe manda por correo a la clienta.
  p.set("payment_intent_data[description]",
    `${nombre} · ${cliente}${negocio ? " (" + negocio + ")" : ""} aceptó el Contrato de servicios de LR Agency ${CONTRATO} (${enlaceContrato}) el ${aceptado.slice(0, 10)}. Permiso de grabación y uso promocional: ${permiso}.`);
  p.set("custom_text[submit][message]", T(
    `Al pagar confirmas que aceptaste el Contrato de servicios de LR Agency ${CONTRATO}: ${enlaceContrato}`,
    `By paying you confirm that you accepted the LR Agency service contract ${CONTRATO}: ${enlaceContrato}`));

  const r = await fetch("https://api.stripe.com/v1/checkout/sessions", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${Deno.env.get("STRIPE_KEY_LILLY")}`,
      "Content-Type": "application/x-www-form-urlencoded",
    },
    body: p,
  });
  const s = await r.json();
  if (!r.ok) {
    console.error("Stripe:", s.error?.message);
    return json({ error: "No se pudo iniciar el pago" }, 502);
  }
  return json({ url: s.url });
});
