// Función de Supabase «resenas» (proyecto Book With Roma, uhfpwamazcqdjerwhhkf).
// Sirve a lragencyweb.com y a lillyreyes.com. Un solo archivo, para poder pegarlo en el panel de Supabase.
// Al publicarla, «Verify JWT» va apagado: las webs la llaman sin sesión, como pago-lragency y pago-lilly.
//
//   GET  ?sitio=lragency|lillyreyes   → reseñas aprobadas de esa web, con total y media reales.
//   POST {sitio, nombre, instagram, estrellas, texto, idioma, acepta, web}
//                                     → guarda la reseña como «pendiente» y avisa por correo.
//   POST {accion: ver|aprobar|rechazar, id, firma}
//                                     → moderación, desde el enlace firmado que llega en el correo.
//
// Tabla y permisos: esquema.sql (tabla web_resenas). Esta función es la única que escribe en ella.
// Secretos que usa (ya existen en el proyecto salvo el último, que es opcional):
//   SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY  los pone Supabase solo.
//   RESEND_API_KEY_LRA, AVISO_REMITENTE      los mismos de «aviso-pago», para mandar el aviso.
//   RESENAS_CORREOS                          a quién avisar, separados por comas. Si falta, AVISO_CORREO_LILLY.
//   RESENAS_SECRETO (opcional)               firma de los enlaces de moderación. Si falta, se usa la clave de servicio.
// Ningún correo ni clave va escrito aquí.

export const SITIOS: Record<string, { nombre: string; url: string }> = {
  lragency: { nombre: "lragencyweb.com", url: "https://lragencyweb.com/#resenas" },
  lillyreyes: { nombre: "lillyreyes.com", url: "https://lillyreyes.com/#resenas" },
};
const ORIGENES = [
  "https://lragencyweb.com", "https://www.lragencyweb.com",
  "https://lillyreyes.com", "https://www.lillyreyes.com",
  "http://localhost:8322", "http://localhost:8323",
];
// Página donde Raudael o Lilly aprueban: vive en la web de la agencia y sirve para las dos webs.
const MODERAR_URL = "https://lragencyweb.com/resenas/moderar/";
export const MAX_POR_IP_AL_DIA = 3;      // envíos desde una misma conexión en 24 h
export const MAX_POR_SITIO_AL_DIA = 40;  // tope general por web en 24 h, para que nadie llene el buzón
const MAX_EN_PORTADA = 60;

export type Fila = {
  id: string; sitio: string; nombre: string; instagram: string; estrellas: number; texto: string;
  idioma: string; estado: string; creada: string; moderada?: string | null;
};
export type Nueva = Pick<Fila, "sitio" | "nombre" | "instagram" | "estrellas" | "texto" | "idioma"> & { ip_hash: string };
export type Db = {
  recientes(filtro: { ip_hash?: string; sitio?: string }, desde: string, tope: number): Promise<number>;
  existe(sitio: string, instagram: string): Promise<boolean>;
  insertar(fila: Nueva): Promise<Fila>;
  aprobadas(sitio: string): Promise<Fila[]>;
  porId(id: string): Promise<Fila | null>;
  moderar(id: string, estado: string, cuando: string): Promise<Fila | null>;
};
export type Deps = {
  db: Db;
  secreto: string;
  avisar: (fila: Fila, enlace: string) => Promise<void>;
  moderarUrl?: string;
};

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const hex = (b: ArrayBuffer) => Array.from(new Uint8Array(b), (x) => x.toString(16).padStart(2, "0")).join("");
const codificar = (t: string) => new TextEncoder().encode(t);

/** Deja el usuario de Instagram en limpio (sin @, sin enlace, en minúsculas) o null si no tiene formato válido.
 *  Comprueba la forma del usuario, no que la cuenta exista ni que sea de quien escribe. */
export function normalizarInstagram(v: unknown): string | null {
  let t = String(v ?? "").trim().toLowerCase();
  t = t.replace(/^https?:\/\//, "").replace(/^(www\.|m\.)?instagram\.com\//, "");
  t = t.replace(/[?#].*$/, "").replace(/\/+$/, "").replace(/^@+/, "");
  if (!/^[a-z0-9_](?:[a-z0-9_.]{0,28}[a-z0-9_])?$/.test(t) || t.includes("..")) return null;
  return t;
}

/** Firma del enlace de moderación: HMAC-SHA256 del id con el secreto del servidor. */
export async function firmar(id: string, secreto: string): Promise<string> {
  const k = await crypto.subtle.importKey("raw", codificar(secreto), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return hex(await crypto.subtle.sign("HMAC", k, codificar("resena:" + id)));
}
function iguales(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}
async function huellaIp(ip: string, secreto: string): Promise<string> {
  return hex(await crypto.subtle.digest("SHA-256", codificar(secreto + "|" + ip))).slice(0, 32);
}

const publica = (f: Fila) => ({
  nombre: f.nombre, instagram: f.instagram, estrellas: f.estrellas, texto: f.texto, fecha: f.creada,
});

export async function manejar(req: Request, deps: Deps): Promise<Response> {
  const origen = req.headers.get("origin") ?? "";
  const cors: Record<string, string> = {
    "Access-Control-Allow-Origin": ORIGENES.includes(origen) ? origen : ORIGENES[0],
    "Access-Control-Allow-Headers": "content-type",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Vary": "Origin",
  };
  const json = (b: unknown, status = 200, extra: Record<string, string> = {}) =>
    new Response(JSON.stringify(b), { status, headers: { ...cors, "Content-Type": "application/json", ...extra } });

  if (req.method === "OPTIONS") return new Response(null, { headers: cors });

  // ---- Leer: solo aprobadas ----
  if (req.method === "GET") {
    const sitio = new URL(req.url).searchParams.get("sitio") ?? "";
    if (!SITIOS[sitio]) return json({ error: "sitio" }, 400);
    const filas = await deps.db.aprobadas(sitio);
    const total = filas.length;
    const media = total ? Math.round((filas.reduce((s, f) => s + f.estrellas, 0) / total) * 10) / 10 : null;
    return json({ resenas: filas.slice(0, MAX_EN_PORTADA).map(publica), total, media }, 200,
      { "Cache-Control": "public, max-age=60" });
  }
  if (req.method !== "POST") return json({ error: "metodo" }, 405);

  let d: Record<string, unknown> = {};
  try { d = await req.json(); } catch { return json({ error: "cuerpo" }, 400); }
  if (!d || typeof d !== "object") return json({ error: "cuerpo" }, 400);

  // ---- Moderar: solo con el enlace firmado del correo ----
  if (d.accion === "ver" || d.accion === "aprobar" || d.accion === "rechazar") {
    const id = String(d.id ?? "").toLowerCase();
    const firma = String(d.firma ?? "").toLowerCase();
    if (!UUID.test(id) || !deps.secreto || !iguales(firma, await firmar(id, deps.secreto))) {
      return json({ error: "enlace" }, 403);
    }
    const fila = d.accion === "ver"
      ? await deps.db.porId(id)
      : await deps.db.moderar(id, d.accion === "aprobar" ? "aprobada" : "rechazada", new Date().toISOString());
    if (!fila) return json({ error: "no_existe" }, 404);
    return json({
      resena: { ...publica(fila), sitio: fila.sitio, web: SITIOS[fila.sitio]?.nombre ?? fila.sitio,
                enlace: SITIOS[fila.sitio]?.url ?? "", estado: fila.estado },
    });
  }

  // ---- Enviar una reseña ----
  // Campo trampa: las personas no lo ven; si viene relleno es un robot. Se responde «ok» y no se guarda nada.
  if (String(d.web ?? "").trim() !== "") return json({ ok: true }, 201);

  const sitio = String(d.sitio ?? "");
  if (!SITIOS[sitio]) return json({ error: "sitio" }, 400);
  const nombre = String(d.nombre ?? "").replace(/\s+/g, " ").trim();
  if (nombre.length < 2 || nombre.length > 60 || /[<>]|https?:|www\./i.test(nombre)) return json({ error: "campo", campo: "nombre" }, 400);
  const instagram = normalizarInstagram(d.instagram);
  if (!instagram) return json({ error: "campo", campo: "instagram" }, 400);
  const estrellas = Number(d.estrellas);
  if (!Number.isInteger(estrellas) || estrellas < 1 || estrellas > 5) return json({ error: "campo", campo: "estrellas" }, 400);
  const texto = String(d.texto ?? "").replace(/\r\n?/g, "\n").replace(/[ \t]+/g, " ").replace(/\n{3,}/g, "\n\n").trim();
  if (texto.length < 10 || texto.length > 600) return json({ error: "campo", campo: "texto" }, 400);
  if (/https?:\/\/|www\.[a-z0-9]/i.test(texto)) return json({ error: "campo", campo: "texto", motivo: "enlace" }, 400);
  if (d.acepta !== true) return json({ error: "campo", campo: "acepta" }, 400);
  const idioma = d.idioma === "en" ? "en" : "es";

  // Límite de envíos: por conexión y, de respaldo, por web.
  const ip = (req.headers.get("x-forwarded-for") ?? "").split(",")[0].trim() || "desconocida";
  const ip_hash = await huellaIp(ip, deps.secreto);
  const desde = new Date(Date.now() - 24 * 3600 * 1000).toISOString();
  if (await deps.db.recientes({ ip_hash }, desde, MAX_POR_IP_AL_DIA) >= MAX_POR_IP_AL_DIA) return json({ error: "limite" }, 429);
  if (await deps.db.recientes({ sitio }, desde, MAX_POR_SITIO_AL_DIA) >= MAX_POR_SITIO_AL_DIA) return json({ error: "limite" }, 429);
  if (await deps.db.existe(sitio, instagram)) return json({ error: "repetida" }, 409);

  let fila: Fila;
  try {
    fila = await deps.db.insertar({ sitio, nombre, instagram, estrellas, texto, idioma, ip_hash });
  } catch (e) {
    const m = (e as Error).message;
    // Dos envíos a la vez con la misma cuenta: el índice único de la tabla deja pasar solo uno.
    if (/23505|web_resenas_una_por_cuenta/.test(m)) return json({ error: "repetida" }, 409);
    console.error("resenas: no se pudo guardar:", m);
    return json({ error: "guardar" }, 500);
  }
  // El aviso no debe tumbar el envío: si el correo falla, la reseña queda guardada y pendiente.
  try {
    const enlace = `${deps.moderarUrl ?? MODERAR_URL}#${fila.id}.${await firmar(fila.id, deps.secreto)}`;
    await deps.avisar(fila, enlace);
  } catch (e) {
    console.error("resenas: no se pudo avisar:", (e as Error).message);
  }
  return json({ ok: true }, 201);
}

// ---------- Conexiones reales (solo se usan dentro de Supabase) ----------

/** Base de datos por la API REST de Supabase, con la clave de servicio. */
export function dbSupabase(url: string, clave: string, pedir: typeof fetch = fetch): Db {
  const tabla = `${url}/rest/v1/web_resenas`;
  const cab = { apikey: clave, Authorization: `Bearer ${clave}`, "Content-Type": "application/json" };
  const q = encodeURIComponent;
  async function leer(consulta: string): Promise<Fila[]> {
    const r = await pedir(`${tabla}?${consulta}`, { headers: cab });
    if (!r.ok) throw new Error(`REST ${r.status}: ${(await r.text()).slice(0, 200)}`);
    return await r.json();
  }
  return {
    async recientes(f, desde, tope) {
      const filtro = f.ip_hash ? `ip_hash=eq.${q(f.ip_hash)}` : `sitio=eq.${q(f.sitio ?? "")}`;
      return (await leer(`select=id&${filtro}&creada=gte.${q(desde)}&limit=${tope}`)).length;
    },
    async existe(sitio, instagram) {
      return (await leer(`select=id&sitio=eq.${q(sitio)}&instagram=eq.${q(instagram)}&estado=neq.rechazada&limit=1`)).length > 0;
    },
    async insertar(fila) {
      const r = await pedir(tabla, { method: "POST", headers: { ...cab, Prefer: "return=representation" }, body: JSON.stringify(fila) });
      if (!r.ok) throw new Error(`REST ${r.status}: ${(await r.text()).slice(0, 200)}`);
      return (await r.json())[0];
    },
    aprobadas: (sitio) => leer(`select=*&sitio=eq.${q(sitio)}&estado=eq.aprobada&order=creada.desc&limit=500`),
    async porId(id) { return (await leer(`select=*&id=eq.${q(id)}&limit=1`))[0] ?? null; },
    async moderar(id, estado, cuando) {
      const r = await pedir(`${tabla}?id=eq.${q(id)}`, {
        method: "PATCH", headers: { ...cab, Prefer: "return=representation" }, body: JSON.stringify({ estado, moderada: cuando }),
      });
      if (!r.ok) throw new Error(`REST ${r.status}: ${(await r.text()).slice(0, 200)}`);
      return (await r.json())[0] ?? null;
    },
  };
}

const esc = (t: string) => t.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c] as string));

/** Correo de aviso: qué escribió, quién, su Instagram y el enlace para decidir. */
export function armarAviso(f: Fila, enlace: string) {
  const web = SITIOS[f.sitio]?.nombre ?? f.sitio;
  const estrellas = "★".repeat(f.estrellas) + "☆".repeat(5 - f.estrellas);
  const perfil = `https://www.instagram.com/${f.instagram}/`;
  const asunto = `Nueva reseña en ${web}: ${estrellas} de ${f.nombre}`;
  const texto = [
    `Nueva reseña en ${web}, pendiente de aprobar.`, "",
    `${estrellas}  (${f.estrellas} de 5)`, `De: ${f.nombre} · @${f.instagram}`, `Su Instagram: ${perfil}`, "",
    f.texto, "", `Revisar y decidir: ${enlace}`, "",
    "Mientras no la apruebes, no se ve en la web. Mira su perfil de Instagram antes de aprobar: la web no comprueba que la cuenta sea de quien escribe.",
  ].join("\n");
  const html = `<div style="font-family:Arial,Helvetica,sans-serif;font-size:16px;line-height:1.55;color:#2A231F;max-width:560px">
<p>Nueva reseña en <strong>${esc(web)}</strong>, pendiente de aprobar.</p>
<p style="font-size:22px;letter-spacing:2px;margin:0">${estrellas} <span style="font-size:14px;letter-spacing:0">(${f.estrellas} de 5)</span></p>
<p><strong>${esc(f.nombre)}</strong> · <a href="${perfil}">@${esc(f.instagram)}</a></p>
<blockquote style="margin:0;padding:12px 16px;border-left:3px solid #C8B6A6;background:#F8F5F0;white-space:pre-line">${esc(f.texto)}</blockquote>
<p style="margin:24px 0"><a href="${esc(enlace)}" style="background:#2A231F;color:#F8F5F0;text-decoration:none;padding:14px 24px;border-radius:999px;font-weight:bold;display:inline-block">Revisar y decidir</a></p>
<p style="font-size:13px;color:#5F554F">Mientras no la apruebes, no se ve en la web. Mira su perfil de Instagram antes de aprobar: la web no comprueba que la cuenta sea de quien escribe.</p>
</div>`;
  return { asunto, texto, html };
}

declare const Deno: { env: { get(k: string): string | undefined }; serve(f: (r: Request) => Promise<Response>): void };

if (typeof Deno !== "undefined") {
  const servicio = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? "";
  const deps: Deps = {
    db: dbSupabase(Deno.env.get("SUPABASE_URL") ?? "", servicio),
    secreto: Deno.env.get("RESENAS_SECRETO") || servicio,
    async avisar(fila, enlace) {
      const para = (Deno.env.get("RESENAS_CORREOS") || Deno.env.get("AVISO_CORREO_LILLY") || "")
        .split(",").map((c) => c.trim()).filter(Boolean);
      if (!para.length) throw new Error("no hay correo de aviso configurado (RESENAS_CORREOS)");
      const c = armarAviso(fila, enlace);
      const r = await fetch("https://api.resend.com/emails", {
        method: "POST",
        headers: {
          Authorization: `Bearer ${Deno.env.get("RESEND_API_KEY_LRA") ?? ""}`,
          "Content-Type": "application/json", "Idempotency-Key": `resena-${fila.id}`,
        },
        body: JSON.stringify({ from: Deno.env.get("AVISO_REMITENTE") ?? "", to: para, subject: c.asunto, html: c.html, text: c.texto }),
      });
      if (!r.ok) throw new Error(`Resend ${r.status}: ${(await r.text()).slice(0, 200)}`);
    },
  };
  Deno.serve(async (req) => {
    try { return await manejar(req, deps); }
    catch (e) {
      console.error("resenas:", (e as Error).message);
      return new Response(JSON.stringify({ error: "interno" }), { status: 500, headers: { "Content-Type": "application/json", "Access-Control-Allow-Origin": "*" } });
    }
  });
}
