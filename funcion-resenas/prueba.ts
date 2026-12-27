// Pruebas de la función «resenas» y de esquema.sql, sin internet y sin tocar Supabase.
// Ejecutar en esta carpeta:  npm install  y luego  node prueba.ts   (Node 23.6 o posterior)
import assert from "node:assert/strict";
import { armarAviso, dbSupabase, firmar, manejar, normalizarInstagram, MAX_POR_IP_AL_DIA, type Deps, type Fila } from "./index.ts";
import { crearBase, dbLocal } from "./local-db.ts";

const pg = await crearBase();
const avisos: { fila: Fila; enlace: string }[] = [];
const deps: Deps = { db: dbLocal(pg), secreto: "secreto-de-prueba", avisar: async (fila, enlace) => { avisos.push({ fila, enlace }); } };
const URL_F = "https://ejemplo.test/functions/v1/resenas";
let ipN = 0;
const enviar = (cuerpo: unknown, ip = `10.0.0.${++ipN}`) =>
  manejar(new Request(URL_F, { method: "POST", headers: { "content-type": "application/json", "x-forwarded-for": ip, origin: "https://lillyreyes.com" }, body: JSON.stringify(cuerpo) }), deps);
const leer = async (sitio: string) => (await manejar(new Request(`${URL_F}?sitio=${sitio}`), deps)).json();
const buena = { sitio: "lillyreyes", nombre: "Persona de Prueba", instagram: "@Prueba.Uno", estrellas: 5, texto: "Texto inventado solo para la prueba local.", idioma: "es", acepta: true, web: "" };

// --- Instagram: formato, no identidad ---
assert.equal(normalizarInstagram("@Lilly_Reyes"), "lilly_reyes");
assert.equal(normalizarInstagram("https://www.instagram.com/prueba.uno/?hl=es"), "prueba.uno");
assert.equal(normalizarInstagram("instagram.com/prueba"), "prueba");
for (const malo of ["", "@", "con espacio", ".punto", "punto.", "dos..puntos", "a".repeat(31), "ñandú", "a/b", "<script>"]) {
  assert.equal(normalizarInstagram(malo), null, `debe rechazar «${malo}»`);
}

// --- Vacío: sin reseñas no hay media ni total inventados ---
assert.deepEqual(await leer("lillyreyes"), { resenas: [], total: 0, media: null });
assert.equal((await manejar(new Request(`${URL_F}?sitio=otra`), deps)).status, 400);

// --- Enviar: queda pendiente, avisa y no se ve ---
let r = await enviar(buena);
assert.equal(r.status, 201);
assert.equal(r.headers.get("access-control-allow-origin"), "https://lillyreyes.com");
assert.equal(avisos.length, 1);
const { fila, enlace } = avisos[0];
assert.equal(fila.estado, "pendiente");
assert.equal(fila.instagram, "prueba.uno");
assert.match(enlace, /^https:\/\/lragencyweb\.com\/resenas\/moderar\/#[0-9a-f-]{36}\.[0-9a-f]{64}$/);
assert.deepEqual(await leer("lillyreyes"), { resenas: [], total: 0, media: null }, "la pendiente no se ve");

// --- Validación campo a campo ---
for (const [cambio, campo] of [
  [{ nombre: "A" }, "nombre"], [{ nombre: "<b>Ana</b>" }, "nombre"], [{ instagram: "no válido" }, "instagram"],
  [{ estrellas: 0 }, "estrellas"], [{ estrellas: 6 }, "estrellas"], [{ estrellas: 4.5 }, "estrellas"], [{ estrellas: "x" }, "estrellas"],
  [{ texto: "corto" }, "texto"], [{ texto: "x".repeat(601) }, "texto"], [{ texto: "Mira esto https://spam.test ahora" }, "texto"],
  [{ acepta: false }, "acepta"],
] as [Record<string, unknown>, string][]) {
  r = await enviar({ ...buena, instagram: "otra_cuenta", ...cambio });
  assert.equal(r.status, 400, JSON.stringify(cambio));
  assert.equal((await r.json()).campo, campo, JSON.stringify(cambio));
}
assert.equal((await enviar({ ...buena, sitio: "otra" })).status, 400);
assert.equal((await manejar(new Request(URL_F, { method: "POST", body: "no es json" }), deps)).status, 400);
assert.equal((await manejar(new Request(URL_F, { method: "DELETE" }), deps)).status, 405);

// --- Campo trampa: responde ok y no guarda ni avisa ---
r = await enviar({ ...buena, instagram: "robot", web: "http://spam.test" });
assert.equal(r.status, 201);
assert.equal((await pg.query("select 1 from web_resenas where instagram = 'robot'")).rows.length, 0);
assert.equal(avisos.length, 1);

// --- Una reseña por cuenta y web; en la otra web sí puede ---
r = await enviar({ ...buena, instagram: "PRUEBA.UNO" });
assert.equal(r.status, 409);
assert.equal((await r.json()).error, "repetida");
assert.equal((await enviar({ ...buena, sitio: "lragency" })).status, 201);

// --- Límite de envíos por conexión ---
for (let i = 0; i < MAX_POR_IP_AL_DIA; i++) assert.equal((await enviar({ ...buena, instagram: `limite_${i}` }, "203.0.113.9")).status, 201);
r = await enviar({ ...buena, instagram: "limite_extra" }, "203.0.113.9");
assert.equal(r.status, 429);
assert.equal((await pg.query("select ip_hash from web_resenas where instagram = 'limite_0'")).rows[0].ip_hash.includes("203.0"), false, "se guarda la huella, no la IP");

// --- Moderación: solo con la firma correcta ---
const [id, firma] = enlace.split("#")[1].split(".");
const moderar = (cuerpo: unknown) => manejar(new Request(URL_F, { method: "POST", body: JSON.stringify(cuerpo) }), deps);
assert.equal((await moderar({ accion: "aprobar", id, firma: "0".repeat(64) })).status, 403);
assert.equal((await moderar({ accion: "aprobar", id, firma: await firmar(id, "otro-secreto") })).status, 403);
assert.equal((await moderar({ accion: "aprobar", id: "no-es-id", firma })).status, 403);
assert.equal((await moderar({ accion: "ver", id: "00000000-0000-4000-8000-000000000000", firma: await firmar("00000000-0000-4000-8000-000000000000", deps.secreto) })).status, 404);
assert.deepEqual(await leer("lillyreyes"), { resenas: [], total: 0, media: null }, "los intentos fallidos no aprueban nada");
r = await moderar({ accion: "ver", id, firma });
assert.equal((await r.json()).resena.estado, "pendiente");
r = await moderar({ accion: "aprobar", id, firma });
assert.equal((await r.json()).resena.estado, "aprobada");

// --- Aprobada: aparece con estrellas e Instagram, sin datos internos ---
let lista = await leer("lillyreyes");
assert.equal(lista.total, 1);
assert.equal(lista.media, 5);
assert.deepEqual(Object.keys(lista.resenas[0]).sort(), ["estrellas", "fecha", "instagram", "nombre", "texto"]);
assert.equal(lista.resenas[0].instagram, "prueba.uno");
assert.equal((await leer("lragency")).total, 0, "cada web solo ve las suyas");
// Media real con decimales
const otra = await deps.db.insertar({ ...buena, instagram: "prueba.dos", estrellas: 4, ip_hash: "x" });
await deps.db.moderar(otra.id, "aprobada", new Date().toISOString());
lista = await leer("lillyreyes");
assert.equal(lista.total, 2);
assert.equal(lista.media, 4.5);
// Rechazar la quita de la web y libera la cuenta para volver a escribir
r = await moderar({ accion: "rechazar", id, firma });
assert.equal((await r.json()).resena.estado, "rechazada");
assert.equal((await leer("lillyreyes")).total, 1);
assert.equal((await enviar({ ...buena })).status, 201);

// --- Seguridad por filas: lo que puede hacer un visitante con la clave pública, directo contra la base ---
const cols = "id, sitio, nombre, instagram, estrellas, texto, idioma, creada";
const pendientes = (await pg.query("select count(*)::int as n from web_resenas where estado <> 'aprobada'")).rows[0] as { n: number };
assert.ok(pendientes.n > 0, "hay reseñas sin aprobar con las que probar");
for (const rol of ["anon", "authenticated"]) {
  await pg.exec(`set role ${rol}`);
  const visibles = (await pg.query(`select ${cols} from web_resenas`)).rows as Fila[];
  assert.equal(visibles.length, 1, `${rol} solo ve la aprobada`);
  assert.equal(visibles[0].instagram, "prueba.dos");
  await assert.rejects(pg.query("select * from web_resenas"), /permission denied/, `${rol} no lee columnas internas`);
  await assert.rejects(pg.query("select ip_hash from web_resenas"), /permission denied/);
  await assert.rejects(pg.query("select estado from web_resenas"), /permission denied/);
  await assert.rejects(pg.query("insert into web_resenas (sitio, nombre, instagram, estrellas, texto) values ('lragency','Intruso','intruso',5,'Texto colado sin pasar por la función')"), /permission denied/, `${rol} no inserta`);
  await assert.rejects(pg.query("update web_resenas set estado = 'aprobada'"), /permission denied/, `${rol} no aprueba`);
  await assert.rejects(pg.query("delete from web_resenas"), /permission denied/, `${rol} no borra`);
  await pg.exec("reset role");
}
assert.equal((await pg.query("select relrowsecurity from pg_class where relname = 'web_resenas'")).rows[0].relrowsecurity, true);
// La tabla tampoco acepta datos fuera de forma aunque lleguen con la clave de servicio
await assert.rejects(pg.query("insert into web_resenas (sitio, nombre, instagram, estrellas, texto) values ('lragency','Ana','ana',9,'Texto suficientemente largo')"), /check/);
await assert.rejects(pg.query("insert into web_resenas (sitio, nombre, instagram, estrellas, texto) values ('lragency','Ana','Con Mayúsculas',5,'Texto suficientemente largo')"), /check/);
// esquema.sql se puede volver a ejecutar sin perder datos
const antes = (await pg.query("select count(*)::int as n from web_resenas")).rows[0];
const { readFileSync } = await import("node:fs");
await pg.exec(readFileSync(new URL("./esquema.sql", import.meta.url), "utf8"));
assert.deepEqual((await pg.query("select count(*)::int as n from web_resenas")).rows[0], antes);

// --- Conexión real con Supabase (REST): se comprueba qué pide, con una red simulada ---
const pedidos: { url: string; metodo: string; cuerpo?: string; cab: Record<string, string> }[] = [];
const red = (async (url: string, o: RequestInit = {}) => {
  pedidos.push({ url: String(url), metodo: o.method ?? "GET", cuerpo: o.body as string, cab: o.headers as Record<string, string> });
  return new Response(JSON.stringify([{ id: "1", creada: "2026-01-01T00:00:00Z" }]), { status: 200 });
}) as typeof fetch;
const real = dbSupabase("https://proyecto.supabase.co", "clave-servicio", red);
await real.recientes({ ip_hash: "abc" }, "2026-12-27T00:00:00.000Z", 3);
await real.existe("lragency", "ana.b");
await real.insertar({ ...buena, instagram: "ana", ip_hash: "abc" });
await real.aprobadas("lillyreyes");
await real.moderar("uuid-1", "aprobada", "2026-12-27T00:00:00.000Z");
assert.equal(pedidos[0].url, "https://proyecto.supabase.co/rest/v1/web_resenas?select=id&ip_hash=eq.abc&creada=gte.2026-12-27T00%3A00%3A00.000Z&limit=3");
assert.equal(pedidos[1].url, "https://proyecto.supabase.co/rest/v1/web_resenas?select=id&sitio=eq.lragency&instagram=eq.ana.b&estado=neq.rechazada&limit=1");
assert.equal(pedidos[2].metodo, "POST");
assert.equal(pedidos[2].cab.Prefer, "return=representation");
assert.equal(pedidos[2].cab.Authorization, "Bearer clave-servicio");
assert.equal(pedidos[3].url, "https://proyecto.supabase.co/rest/v1/web_resenas?select=*&sitio=eq.lillyreyes&estado=eq.aprobada&order=creada.desc&limit=500");
assert.equal(pedidos[4].metodo, "PATCH");
assert.equal(pedidos[4].url, "https://proyecto.supabase.co/rest/v1/web_resenas?id=eq.uuid-1");
assert.deepEqual(JSON.parse(pedidos[4].cuerpo!), { estado: "aprobada", moderada: "2026-12-27T00:00:00.000Z" });

// --- Correo de aviso: escapa lo que escribe la gente ---
const aviso = armarAviso({ ...fila, nombre: "Ana <b>", texto: "Me gustó <script>" }, enlace);
assert.ok(aviso.html.includes("Ana &lt;b&gt;") && aviso.html.includes("&lt;script&gt;") && !aviso.html.includes("<script>"));
assert.ok(aviso.texto.includes("https://www.instagram.com/prueba.uno/") && aviso.texto.includes(enlace));
assert.match(aviso.asunto, /^Nueva reseña en lillyreyes\.com: ★★★★★ de Ana/);

// --- Si el correo falla, la reseña queda guardada igualmente ---
const sinCorreo: Deps = { ...deps, avisar: async () => { throw new Error("Resend caído (simulado)"); } };
const errores: string[] = []; const ce = console.error; console.error = (...a) => { errores.push(a.join(" ")); };
r = await manejar(new Request(URL_F, { method: "POST", headers: { "x-forwarded-for": "10.9.9.9" }, body: JSON.stringify({ ...buena, instagram: "sin_correo" }) }), sinCorreo);
console.error = ce;
assert.equal(r.status, 201);
assert.equal((await pg.query("select estado from web_resenas where instagram = 'sin_correo'")).rows[0].estado, "pendiente");
assert.ok(errores.some((e) => e.includes("no se pudo avisar")));

await pg.close();
console.log("ok: todas las pruebas de reseñas pasan");
