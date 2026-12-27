-- Reseñas de lragencyweb.com y lillyreyes.com.
-- Proyecto de Supabase: Book With Roma (uhfpwamazcqdjerwhhkf), el mismo de pago-lragency y pago-lilly.
-- Crea UNA tabla nueva y no toca ninguna otra. Se puede ejecutar más de una vez sin romper nada.
--
-- Quién puede hacer qué:
--   · Visitante (clave pública): solo LEE las reseñas aprobadas, y solo sus columnas públicas.
--     No puede insertar, cambiar ni borrar directamente.
--   · Función «resenas» (clave de servicio, solo en el servidor): recibe los envíos del formulario,
--     aplica el campo trampa y el límite de envíos, guarda la reseña como «pendiente» y la modera.

create table if not exists public.web_resenas (
  id         uuid primary key default gen_random_uuid(),
  sitio      text not null check (sitio in ('lragency', 'lillyreyes')),
  nombre     text not null check (char_length(nombre) between 2 and 60),
  instagram  text not null check (instagram ~ '^[a-z0-9_]([a-z0-9_.]{0,28}[a-z0-9_])?$' and instagram !~ '\.\.'),
  estrellas  smallint not null check (estrellas between 1 and 5),
  texto      text not null check (char_length(texto) between 10 and 600),
  idioma     text not null default 'es' check (idioma in ('es', 'en')),
  estado     text not null default 'pendiente' check (estado in ('pendiente', 'aprobada', 'rechazada')),
  creada     timestamptz not null default now(),
  moderada   timestamptz,
  ip_hash    text
);

comment on table public.web_resenas is
  'Reseñas de clientas de lragencyweb.com y lillyreyes.com. Solo se muestran las de estado = aprobada.';
comment on column public.web_resenas.ip_hash is
  'Huella de la IP (no la IP), solo para limitar envíos repetidos. Nunca se muestra.';

-- Una reseña por cuenta de Instagram y web (las rechazadas no cuentan).
create unique index if not exists web_resenas_una_por_cuenta
  on public.web_resenas (sitio, instagram) where estado <> 'rechazada';
create index if not exists web_resenas_listado on public.web_resenas (sitio, estado, creada desc);
create index if not exists web_resenas_limite on public.web_resenas (ip_hash, creada desc);

-- Seguridad por filas, activa desde el primer momento.
alter table public.web_resenas enable row level security;

revoke all on public.web_resenas from anon, authenticated;
grant select (id, sitio, nombre, instagram, estrellas, texto, idioma, creada)
  on public.web_resenas to anon, authenticated;

drop policy if exists "web_resenas: leer solo las aprobadas" on public.web_resenas;
create policy "web_resenas: leer solo las aprobadas" on public.web_resenas
  for select to anon, authenticated
  using (estado = 'aprobada');

-- No hay políticas de insert, update ni delete: desde fuera no se puede escribir.
