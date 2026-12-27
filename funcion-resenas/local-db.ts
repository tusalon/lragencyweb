// Solo para probar en local: un Postgres de verdad en memoria (PGlite) con esquema.sql aplicado.
// Imita lo que hay en Supabase: los roles anon (visitante) y authenticated, y la clave de servicio (aquí, el dueño).
import { readFileSync } from "node:fs";
import { PGlite } from "@electric-sql/pglite";
import type { Db, Fila } from "./index.ts";

export async function crearBase() {
  const pg = new PGlite();
  await pg.exec("create role anon nologin; create role authenticated nologin; grant usage on schema public to anon, authenticated;");
  // Supabase da por defecto todos los permisos de las tablas nuevas a anon y authenticated: el esquema debe quitarlos.
  await pg.exec("alter default privileges in schema public grant all on tables to anon, authenticated;");
  await pg.exec(readFileSync(new URL("./esquema.sql", import.meta.url), "utf8"));
  return pg;
}

const fila = (r: any): Fila => ({ ...r, creada: new Date(r.creada).toISOString(), moderada: r.moderada ? new Date(r.moderada).toISOString() : null });

export function dbLocal(pg: PGlite): Db {
  const uno = async (sql: string, p: unknown[]) => { const r = await pg.query(sql, p); return r.rows[0] ? fila(r.rows[0]) : null; };
  return {
    async recientes(f, desde, tope) {
      const col = f.ip_hash ? "ip_hash" : "sitio";
      const r = await pg.query(`select id from web_resenas where ${col} = $1 and creada >= $2 limit ${Number(tope)}`, [f.ip_hash ?? f.sitio, desde]);
      return r.rows.length;
    },
    async existe(sitio, instagram) {
      return (await pg.query("select 1 from web_resenas where sitio = $1 and instagram = $2 and estado <> 'rechazada' limit 1", [sitio, instagram])).rows.length > 0;
    },
    async insertar(n) {
      return (await uno(
        "insert into web_resenas (sitio, nombre, instagram, estrellas, texto, idioma, ip_hash) values ($1,$2,$3,$4,$5,$6,$7) returning *",
        [n.sitio, n.nombre, n.instagram, n.estrellas, n.texto, n.idioma, n.ip_hash]))!;
    },
    async aprobadas(sitio) {
      return (await pg.query("select * from web_resenas where sitio = $1 and estado = 'aprobada' order by creada desc limit 500", [sitio])).rows.map(fila);
    },
    porId: (id) => uno("select * from web_resenas where id = $1", [id]),
    moderar: (id, estado, cuando) => uno("update web_resenas set estado = $2, moderada = $3 where id = $1 returning *", [id, estado, cuando]),
  };
}
