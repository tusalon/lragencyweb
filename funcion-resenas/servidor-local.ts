// Servidor local para probar las reseñas en las dos webs SIN tocar Supabase.
// Usa la misma función (index.ts) y el mismo esquema.sql, sobre un Postgres en memoria:
// al cerrarlo se borra todo lo que se haya enviado. En vez de mandar un correo, escribe aquí el enlace de moderación.
//   npm install && node servidor-local.ts        → http://localhost:8799/resenas
// En el navegador, en cada web local:  localStorage.setItem('resenas_api', 'http://localhost:8799/resenas')
import { createServer } from "node:http";
import { manejar, type Deps } from "./index.ts";
import { crearBase, dbLocal } from "./local-db.ts";

const PUERTO = Number(process.env.PUERTO ?? 8799);
const pg = await crearBase();
const deps: Deps = {
  db: dbLocal(pg),
  secreto: "secreto-solo-local",
  moderarUrl: process.env.MODERAR_URL ?? "http://localhost:8322/resenas/moderar/",
  avisar: async (f, enlace) => { console.log(`AVISO ${f.sitio} ${f.estrellas}★ @${f.instagram}\nMODERAR ${enlace}`); },
};

createServer(async (req, res) => {
  const trozos: Buffer[] = [];
  for await (const t of req) trozos.push(t as Buffer);
  const cab = new Headers();
  for (const [k, v] of Object.entries(req.headers)) if (typeof v === "string") cab.set(k, v);
  if (!cab.has("x-forwarded-for")) cab.set("x-forwarded-for", req.socket.remoteAddress ?? "local");
  const tieneCuerpo = req.method !== "GET" && req.method !== "HEAD";
  const r = await manejar(new Request(`http://localhost:${PUERTO}${req.url}`, {
    method: req.method, headers: cab, body: tieneCuerpo ? Buffer.concat(trozos) : undefined,
  }), deps);
  res.writeHead(r.status, Object.fromEntries(r.headers));
  res.end(Buffer.from(await r.arrayBuffer()));
}).listen(PUERTO, "127.0.0.1", () => console.log(`reseñas en local: http://localhost:${PUERTO}/resenas (datos en memoria)`));
