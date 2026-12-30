#!/usr/bin/env python3
"""Genera index.html (español) y en/index.html (inglés) para la web de LR Agency."""
import sys, os, json, urllib.parse

OUT = sys.argv[1]
WA = "13053216122"  # +1 (305) 321-6122, dado por Raudael el 16 dic
DOMINIO = "lragencyweb.com"  # confirmado por Raudael el 16 dic
EJEMPLO = "https://lillyreyes.com"
TIENDA = "https://lrproline.com"

# Precios: (regular, lanzamiento). Los usan los planes y la página de pagos.
PRECIO = {"Essential": ("$800", "$600"), "Professional": ("$1,000", "$800"), "Premium": ("$1,400", "$1,000")}

# Cobro con Stripe, como en lillyreyes.com: el botón llama a una función de Supabase
# (funcion-pago/index.ts) que crea el pago en Stripe al momento y devuelve el enlace.
# Los montos viven en la función, no en la web. Vacío = los botones abren WhatsApp.
# Versión del contrato de servicio que la clienta acepta al pagar (contrato/<versión>/). Debe coincidir con la función.
CONTRATO = "v2"
PAGO_API = "https://uhfpwamazcqdjerwhhkf.supabase.co/functions/v1/pago-lragency"

# Reseñas: función de Supabase «resenas» (funcion-resenas/index.ts), en el mismo proyecto que los pagos.
# Guarda cada reseña como pendiente y solo devuelve las aprobadas. Vacío = la sección no se genera.
RESENAS_API = "https://uhfpwamazcqdjerwhhkf.supabase.co/functions/v1/resenas"
# Enlace de quien recomienda: lragencyweb.com/?ref=nombre. Se recuerda en el navegador y rellena la pregunta al pagar.
REF_JS = r"""(function(){try{var r=(new URLSearchParams(location.search).get('ref')||'').replace(/[_-]+/g,' ').replace(/[^A-Za-zÀ-ÿ0-9 .']/g,' ').replace(/\s+/g,' ').trim().slice(0,60).replace(/(^| )(\S)/g,function(m,a,b){return a+b.toUpperCase()});if(r)localStorage.setItem('lr_ref',r)}catch(e){}})();"""
ESTRELLA = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M12 2.9l2.8 5.8 6.4.9-4.6 4.5 1.1 6.3L12 17.4l-5.7 3 1.1-6.3-4.6-4.5 6.4-.9z"/></svg>'

def mitad(precio):
    n = int(precio.replace("$", "").replace(",", ""))
    return f"${n // 2:,}"

ICON = {
 "laptop": '<svg viewBox="0 0 48 48"><rect x="9" y="10" width="30" height="20" rx="2"/><path d="M4 36h40l-3 4H7z"/><path d="M20 36h8"/></svg>',
 "pluma": '<svg viewBox="0 0 48 48"><path d="M24 5l11 16-11 20-11-20z"/><circle cx="24" cy="23" r="3"/><path d="M24 5v15"/><path d="M17 42h14"/></svg>',
 "capas": '<svg viewBox="0 0 48 48"><path d="M24 7l18 9-18 9-18-9z"/><path d="M6 24l18 9 18-9"/><path d="M6 32l18 9 18-9"/></svg>',
 "bolsa": '<svg viewBox="0 0 48 48"><path d="M10 16h28l-2 25H12z"/><path d="M18 20v-6a6 6 0 0 1 12 0v6"/></svg>',
 "birrete": '<svg viewBox="0 0 48 48"><path d="M4 18l20-9 20 9-20 9z"/><path d="M12 22v10c0 3 6 6 12 6s12-3 12-6V22"/><path d="M44 18v12"/></svg>',
 "brillo": '<svg viewBox="0 0 48 48"><path d="M24 6c1.5 9 4 11.5 13 13-9 1.5-11.5 4-13 13-1.5-9-4-11.5-13-13 9-1.5 11.5-4 13-13z"/><path d="M38 31c.6 3.4 1.6 4.4 5 5-3.4.6-4.4 1.6-5 5-.6-3.4-1.6-4.4-5-5 3.4-.6 4.4-1.6 5-5z"/></svg>',
}

def wa(msg):
    return f"https://wa.me/{WA}?text=" + urllib.parse.quote(msg)

def build(L):
    es = L == "es"
    T = (lambda a, b: a if es else b)
    pre = "" if es else "../"
    otro = "en/" if es else "../"
    base = f"https://{DOMINIO}/" if DOMINIO else None
    propias = (f'''<link rel="canonical" href="{base}{"" if es else "en/"}">
<link rel="alternate" hreflang="es" href="{base}">
<link rel="alternate" hreflang="en" href="{base}en/">
<meta property="og:image" content="{base}img/lr-agency.png">''') if base else ""

    planes = [
      dict(n="Essential", antes=PRECIO["Essential"][0], p=PRECIO["Essential"][1],
           para=T("Para profesionales que quieren una presencia digital clara, mostrar sus servicios y recibir reservas por WhatsApp.",
                  "For professionals who want a clear online presence, to show their services and take bookings on WhatsApp."),
           inc=[T("Web de una página con tu foto y tu estilo","One-page site with your photo and your style"),
                T("Servicios y precios","Services and prices"),
                T("Galería de tus trabajos","Gallery of your work"),
                T("Sección Sobre mí","About me section"),
                T("Contacto y mapa","Contact and map"),
                T("Botón de WhatsApp para reservas","WhatsApp button for bookings"),
                T("Tu propio dominio conectado, con HTTPS","Your own domain connected, with HTTPS")], mas=None, dest=False),
      dict(n="Professional", antes=PRECIO["Professional"][0], p=PRECIO["Professional"][1],
           para=T("Para profesionales y educadoras que necesitan presentar sus servicios o cursos de forma más completa y visual.",
                  "For professionals and educators who need a fuller, more visual presentation of their services or courses."),
           inc=[T("Diseño premium a medida","Premium custom design"),
                T("Animaciones y videos de tu estudio","Animations and videos of your studio"),
                T("Galería dinámica","Dynamic gallery"),
                T("Fichas detalladas de cursos o servicios","Detailed pages for courses or services")],
           mas=T("Todo lo de Essential, más:","Everything in Essential, plus:"), dest=False),
      dict(n="Premium", antes=PRECIO["Premium"][0], p=PRECIO["Premium"][1],
           para=T("Para negocios que quieren cobrar y vender directo desde su web, con pagos online.",
                  "For businesses that want to take payments and sell directly from their site."),
           inc=[T("Pagos online con Stripe","Online payments with Stripe"),
                T("Depósitos o pagos completos","Deposits or full payments"),
                T("Tarjetas, y Apple Pay y Google Pay si Stripe los habilita","Cards, plus Apple Pay and Google Pay where Stripe enables them"),
                T("Aviso cuando entra un pago","Notice when a payment comes in")],
           mas=T("Todo lo de Professional, más:","Everything in Professional, plus:"), dest=True),
    ]

    def plan_html(pl):
        lis = (f'<li class="mas">{pl["mas"]}</li>' if pl["mas"] else "") + "".join(f"<li>{i}</li>" for i in pl["inc"])
        cinta = f'<span class="cinta">{T("Recomendado · como lillyreyes.com","Recommended · like lillyreyes.com")}</span>' if pl["dest"] else ""
        btncls = "btn-osc" if pl["dest"] else "btn-linea"
        return f'''<article class="plan{' dest' if pl['dest'] else ''} rv">{cinta}
        <h3>{pl['n']}</h3><p class="para">{pl['para']}</p>
        <div class="antes">{T("Precio regular","Regular price")} {pl['antes']}</div>
        <div class="precio">{pl['p']} <small>{T("pago único","one-time")}</small></div>
        <p class="nota">{T("Precio de lanzamiento · 5 primeras clientas","Launch price · first 5 clients")}</p>
        <ul>{lis}</ul>
        <a class="btn {btncls}" href="{T("pagar/","pay/")}#{pl['n'].lower()}">{T("Quiero el","I want")} {pl['n']}</a>
      </article>'''

    publico = [
      ("pluma", T("Manicuristas y profesionales","Nail techs and independent pros"),
                T("Muestra tus trabajos, servicios y precios, y recibe reservas.","Show your work, services and prices, and take bookings.")),
      ("birrete", T("Educadoras y academias","Educators and academies"),
                T("Presenta tus formaciones, organiza inscripciones y vende tus cursos.","Present your courses, organize sign-ups and sell your classes.")),
      ("bolsa", T("Marcas de belleza","Beauty brands"),
                T("Presenta tus productos, crea tu catálogo y vende online.","Present your products, build your catalog and sell online.")),
      ("brillo", T("Otros negocios","Other businesses"),
                T("Esteticistas, maquilladoras, peluquerías, fotógrafas, coaches y emprendimientos.","Estheticians, makeup artists, hair salons, photographers, coaches and small businesses.")),
    ]

    tipos = [
      (T("Manicurista","Nail tech"), T("Servicios, galería, precios y WhatsApp.","Services, gallery, prices and WhatsApp."),
       T("Reservas online, depósitos, promociones y blog.","Online booking, deposits, promotions and a blog.")),
      (T("Educadora","Educator"), T("Catálogo de cursos, fechas y modalidades.","Course catalog, dates and formats."),
       T("Pagos, cursos grabados, área privada y academia virtual.","Payments, recorded courses, a members area and an online academy.")),
      (T("Marca de productos","Product brand"), T("Catálogo y presentación de productos.","Catalog and product showcase."),
       T("Tienda, carrito, pagos, envíos y automatizaciones.","Store, cart, payments, shipping and automations.")),
      (T("Profesional de belleza","Beauty professional"), T("Perfil, servicios, portafolio y contacto.","Profile, services, portfolio and contact."),
       T("Reservas, formularios, varios idiomas y contenido.","Bookings, forms, more languages and content.")),
    ]

    studio = [
      (T("Identidad de marca","Brand identity"), T("Logotipo, paleta de colores, tipografías y guía de uso.","Logo, color palette, typefaces and usage guide.")),
      (T("Dirección creativa","Creative direction"), T("Estilo, referencias y lenguaje visual coherente en web y redes.","Style, references and one visual language across web and social.")),
      (T("Imagen profesional","Professional image"), T("Fotos de portada, curaduría de tu galería y qué especialidades destacar.","Cover photos, gallery curation and which specialties to feature.")),
      (T("Servicios y precios","Services and pricing"), T("Tu menú ordenado: qué incluye cada servicio, tiempos, depósitos y políticas.","Your menu organized: what each service includes, timing, deposits and policies.")),
      (T("Educadoras y academias","Educators and academies"), T("Catálogo de cursos, módulos, modalidades y paso a lo digital.","Course catalog, modules, formats and moving online.")),
      (T("Textos y fotografía","Copy and photography"), T("Textos para cada sección y guía de las fotos y videos que necesitas.","Copy for every section and a guide to the photos and videos you need.")),
    ]

    pasos = [
      (T("Diagnóstico","Discovery"), T("Día 1. Conocemos tu negocio, tu público y lo que quieres lograr.","Day 1. We learn your business, your audience and your goals.")),
      (T("Dirección y estructura","Direction and structure"), T("Día 1 y 2. Definimos estilo, secciones, textos y llamadas a la acción.","Days 1–2. We set the style, sections, copy and calls to action.")),
      (T("Diseño y desarrollo","Design and build"), T("Días 2 a 4. Creamos tu web desde cero y configuramos lo contratado.","Days 2–4. We build your site from scratch and set up your features.")),
      (T("Revisión y pruebas","Review and testing"), T("Día 4 y 5. Ves avances, pides ajustes y probamos todo en el móvil.","Days 4–5. You see progress, ask for changes and we test everything on mobile.")),
      (T("Publicación y entrega","Launch and handoff"), T("Día 5. Publicamos con tu dominio y te dejamos instrucciones.","Day 5. We launch on your domain and hand you simple instructions.")),
    ]

    faq = [
      (T("¿De verdad está lista en 5 días hábiles?","Is it really ready in 5 business days?"),
       T("Sí, para los planes Essential, Professional y Premium. Los 5 días hábiles cuentan desde que recibimos tu anticipo, el cuestionario de inicio y tus materiales (textos, fotos, logo y precios). Para avanzar rápido, ten a mano tus fotos, textos y precios; si te falta algo, te ayudamos con nuestro Creative Studio. La aprobación de Stripe depende de Stripe.",
         "Yes, for the Essential, Professional and Premium plans. The 5 business days start once we have your deposit, the kickoff questionnaire and your materials (copy, photos, logo and prices). To move fast, have your photos, copy and prices handy; if something is missing, our Creative Studio can help. Stripe approval depends on Stripe.")),
      (T("¿Usan plantillas?","Do you use templates?"),
       T("No. Cada web se diseña desde cero con tu identidad, tus colores y tu forma de trabajar. No repetimos la misma plantilla para todas.",
         "No. Every site is designed from scratch around your identity, your colors and the way you work. We never reuse one template for everyone.")),
      (T("¿Cómo se paga?","How does payment work?"),
       T(f'50% de anticipo para empezar y 50% antes de publicar. El precio de tu plan es un pago único por el diseño y desarrollo. Puedes pagar con tarjeta en nuestra <a href="{pre}pagar/">página de pagos</a>, con Stripe.',
         f'50% deposit to start and 50% before launch. Your plan price is a one-time payment for design and development. You can pay by card on our <a href="pay/">payments page</a>, through Stripe.')),
      (T("¿Hay costos aparte?","Are there other costs?"),
       T("Puede haberlos: el dominio y su renovación anual, el alojamiento, las comisiones de Stripe y plataformas externas que elijas. Te los explicamos antes de contratar.",
         "There can be: the domain and its yearly renewal, hosting, Stripe fees and any outside platforms you choose. We explain them before you sign.")),
      (T("¿El dominio es mío?","Is the domain mine?"),
       T("Sí. Lo registramos a tu nombre, o nos aseguramos de que tengas siempre el control y el acceso.",
         "Yes. We register it in your name, or make sure you always keep control and access.")),
      (T("¿Cuántos cambios puedo pedir?","How many changes can I ask for?"),
       T("Incluimos dos rondas de ajustes dentro de lo acordado. Después de publicada, cada cambio menor cuesta $100.",
         "Two rounds of changes are included within the agreed scope. After launch, each minor change is $100.")),
      (T("¿Puedo empezar con un plan y subir después?","Can I start small and upgrade later?"),
       T("Sí. Pagas solo la diferencia entre tu plan y el nuevo, siempre que el alcance sea el mismo.",
         "Yes. You only pay the difference between your plan and the new one, as long as the scope stays the same.")),
      (T("¿Puedo ver una web terminada?","Can I see a finished site?"),
       T(f'Sí: <a href="{EJEMPLO}" target="_blank" rel="noopener">lillyreyes.com</a> es una web Premium hecha por nosotros, y <a href="{TIENDA}" target="_blank" rel="noopener">lrproline.com</a> es una tienda online.',
         f'Yes: <a href="{EJEMPLO}" target="_blank" rel="noopener">lillyreyes.com</a> is a Premium site we built, and <a href="{TIENDA}" target="_blank" rel="noopener">lrproline.com</a> is an online store.')),
    ]

    chk = lambda name, vals: "".join(f'<label><input type="checkbox" name="{name}" value="{v}"> {v}</label>' for v in vals)
    rad = lambda name, vals: "".join(f'<label><input type="radio" name="{name}" value="{v}"> {v}</label>' for v in vals)

    form_labels = dict(
      nombre=T("Tu nombre","Your name"), negocio=T("Tu negocio o Instagram","Your business or Instagram"),
      tipo=T("¿Qué tipo de negocio tienes?","What kind of business do you have?"),
      plan=T("¿Qué plan te interesa?","Which plan interests you?"),
      q1=T("¿Qué tipo de clientas o alumnas quieres atraer?","What kind of clients or students do you want to attract?"),
      q2=T("¿Cuál es tu especialidad y qué servicio o curso quieres destacar?","What's your specialty, and which service or course do you want to feature?"),
      q3=T("¿Qué quieres que las personas sientan al entrar a tu web?","What do you want people to feel when they visit your site?"),
      q4=T("¿Qué quieres recibir por tu web?","What do you want your site to handle?"),
      q5=T("¿Qué materiales tienes ya?","What materials do you already have?"),
      q6=T("¿Cómo te gustaría que creciera tu negocio en 12 a 24 meses?","How would you like your business to grow in the next 12–24 months?"),
    )
    tipos_val = [T("Manicurista","Nail tech"), T("Educadora o academia","Educator or academy"), T("Marca de productos","Product brand"), T("Otro negocio","Other business")]
    planes_val = ["Essential", "Professional", "Premium", T("Aún no sé","Not sure yet")]
    q4_val = [T("Reservas","Bookings"), T("Solicitudes","Inquiries"), T("Pagos","Payments"), T("Vender productos","Product sales")]
    q5_val = [T("Logo","Logo"), T("Fotos","Photos"), T("Videos","Videos"), T("Textos","Copy"), T("Lista de precios","Price list")]

    palabras = [T("Manicuristas","Nail techs"), T("Educadoras","Educators"), T("Academias","Academies"), T("Marcas de belleza","Beauty brands"),
                T("Tiendas online","Online stores"), T("Reservas por WhatsApp","WhatsApp bookings"), T("Pagos con tarjeta","Card payments"), T("Dominio a tu nombre","Domain in your name")]
    pista = "".join(f"<span>{p}</span>" for p in palabras)
    # Cifras: solo datos que ya están en esta misma página (plazo, planes, rondas y anticipo).
    cifras = [
      ("5", "", T("días hábiles","business days"), T("Para tener tu web publicada.","To have your site live.")),
      ("3", "", T("planes","plans"), T(f"De pago único, desde {PRECIO['Essential'][1]}.", f"One-time payment, from {PRECIO['Essential'][1]}.")),
      ("2", "", T("rondas de ajustes","rounds of changes"), T("Incluidas dentro de lo acordado.","Included within scope.")),
      ("50", "%", T("para empezar","to start"), T("Y el resto antes de publicar.","The rest before launch.")),
    ]

    # Reseñas: sin ninguna aprobada solo se ve la invitación; resenas.js pinta las aprobadas que devuelve la función.
    def estrella_op(n):
        nombre = T("1 estrella", "1 star") if n == 1 else T(f"{n} estrellas", f"{n} stars")
        return f'<label><input type="radio" name="estrellas" value="{n}" aria-describedby="e-estrellas">{ESTRELLA}<span class="res-sr">{nombre}</span></label>'
    resenas = f'''<section class="suave resenas" id="resenas" aria-labelledby="t-resenas" data-resenas data-api="{RESENAS_API}" data-sitio="lragency"><div class="wrap">
  <div class="cabeza rv"><span class="eyebrow">{T("Reseñas","Reviews")}</span>
    <h2 id="t-resenas"><span class="res-tit-vacio">{T("¿Ya tienes tu web? <em>Cuéntanos cómo fue.</em>","Already have your site? <em>Tell us how it went.</em>")}</span><span class="res-tit-con">{T("Lo que dicen <em>nuestras clientas</em>","What <em>our clients</em> say")}</span></h2></div>
  <div class="res-resumen" data-res="resumen" hidden><b data-res="media"></b><span data-res="media-estrellas"></span><span class="res-total" data-res="total"></span></div>
  <ul class="res-lista" data-res="lista" data-visibles="6" hidden></ul>
  <p class="res-mas"><button class="btn btn-linea" type="button" data-res="mas" hidden>{T("Ver más reseñas","See more reviews")}</button></p>
  <div class="res-invita rv">
    <p data-res="invita-texto" data-con="{T("¿Trabajaste con nosotros? Deja también la tuya.","Worked with us? Leave yours too.")}">{T("Aún no hay reseñas publicadas. Si trabajaste con nosotros, la primera puede ser la tuya.","No reviews published yet. If you worked with us, yours can be the first.")}</p>
    <button class="btn btn-osc" type="button" data-res="abrir" aria-expanded="false" aria-controls="res-form" hidden>{T("Dejar mi reseña","Leave my review")}</button>
    <noscript><p class="res-nota">{T("Para dejar tu reseña necesitas activar JavaScript, o puedes escribirnos por WhatsApp.","To leave a review you need JavaScript enabled, or you can message us on WhatsApp.")}</p></noscript>
  </div>
  <form class="form res-form" id="res-form" data-res="form" novalidate hidden>
    <fieldset class="campo res-puntos" data-campo="estrellas"><legend>{T("Tu valoración","Your rating")}</legend>
      <div class="res-elige">{"".join(estrella_op(n) for n in range(1, 6))}</div>
      <p class="res-error" id="e-estrellas" hidden></p></fieldset>
    <div class="campo" data-campo="texto"><label for="res-texto">{T("Tu reseña","Your review")}</label>
      <textarea id="res-texto" name="texto" rows="5" maxlength="600" aria-describedby="a-texto e-texto"></textarea>
      <p class="res-ayuda" id="a-texto"><span data-res="cuenta">0</span> / 600</p>
      <p class="res-error" id="e-texto" hidden></p></div>
    <div class="dos">
      <div class="campo" data-campo="nombre"><label for="res-nombre">{T("Tu nombre","Your name")}</label>
        <input type="text" id="res-nombre" name="nombre" autocomplete="name" maxlength="60" aria-describedby="e-nombre">
        <p class="res-error" id="e-nombre" hidden></p></div>
      <div class="campo" data-campo="instagram"><label for="res-instagram">{T("Tu Instagram","Your Instagram")}</label>
        <div class="res-arroba"><span aria-hidden="true">@</span><input type="text" id="res-instagram" name="instagram" maxlength="80" autocapitalize="none" autocorrect="off" spellcheck="false" autocomplete="off" placeholder="{T("tunombre","yourname")}" aria-describedby="a-instagram e-instagram"></div>
        <p class="res-ayuda" id="a-instagram">{T("Tu reseña enlazará a tu perfil.","Your review will link to your profile.")}</p>
        <p class="res-error" id="e-instagram" hidden></p></div>
    </div>
    <div class="res-trampa" aria-hidden="true"><label for="res-web">{T("Sitio web (déjalo vacío)","Website (leave empty)")}</label><input type="text" id="res-web" name="web" tabindex="-1" autocomplete="off"></div>
    <label class="acepto res-acepto" data-campo="acepta"><input type="checkbox" name="acepta" aria-describedby="e-acepta"> <span>{T("Acepto que mi nombre, mi Instagram y mi reseña se publiquen en esta web.","I agree to have my name, my Instagram and my review published on this site.")}</span></label>
    <p class="res-error" id="e-acepta" hidden></p>
    <p class="res-error res-general" data-res="general" role="alert" hidden></p>
    <div class="res-botones"><button class="btn btn-osc" type="submit">{T("Enviar reseña","Send review")}</button><button class="btn btn-linea" type="button" data-res="cancelar">{T("Cancelar","Cancel")}</button></div>
    <p class="privado">{T("Leemos cada reseña antes de publicarla. Si después quieres cambiarla o borrarla, escríbenos por WhatsApp.","We read every review before publishing it. If you later want to change or remove it, message us on WhatsApp.")}</p>
  </form>
  <div class="res-gracias" data-res="gracias" role="status" hidden><b>{T("¡Gracias!","Thank you!")}</b><p>{T("Recibimos tu reseña. La publicaremos aquí en cuanto la revisemos.","We got your review. We'll publish it here as soon as we've read it.")}</p></div>
</div></section>
''' if RESENAS_API else ""
    resenas_js = f'<script src="{pre}js/resenas.js?v=1" defer></script>\n' if RESENAS_API else ""
    resenas_pie = f'<a href="#resenas">{T("Reseñas","Reviews")}</a>·' if RESENAS_API else ""

    import json
    js_labels = json.dumps({k: v for k, v in form_labels.items()}, ensure_ascii=False)
    saludo = T("Hola, quiero mi web. Estas son mis respuestas:", "Hi, I want my website. Here are my answers:")

    html = f'''<!DOCTYPE html>
<html lang="{L}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{T("Webs a medida para belleza, lista en 5 días hábiles · LR Agency","Custom websites for beauty businesses, ready in 5 business days · LR Agency")}</title>
<meta name="description" content="{T("Diseñamos webs desde cero para manicuristas, educadoras y marcas de belleza. Lista en 5 días hábiles, desde $600 de pago único, con reservas por WhatsApp y cobro con tarjeta.","We design websites from scratch for nail techs, educators and beauty brands. Ready in 5 business days, from a one-time $600, with WhatsApp bookings and card payments.")}">
{propias}
<meta property="og:title" content="{T("Tu negocio merece su propio espacio digital","Your business deserves its own digital space")}">
<meta property="og:description" content="{T("Webs a medida para belleza, listas en 5 días hábiles.","Custom websites for beauty businesses, ready in 5 business days.")}">
<meta name="theme-color" content="#F8F5F0">
<link rel="icon" type="image/png" href="{pre}img/favicon.png">
<link rel="apple-touch-icon" href="{pre}img/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700&family=Playfair+Display:ital,wght@0,500;0,600;1,500;1,600&display=swap">
<link rel="stylesheet" href="{pre}css/estilo.css?v=13">
<script>document.documentElement.classList.add('js')</script>
<script>{REF_JS}</script>
</head>
<body id="inicio">

<nav class="flota" aria-label="{T("Principal","Main")}"><div class="wrap">
  <a class="marca" href="#inicio"><img src="{pre}img/lr-monograma.webp" alt="" width="36" height="27">LR Agency <small>· {T("Webs a medida","Custom websites")}</small></a>
  <div class="menu">
    <a class="ocultable" href="#planes">{T("Planes","Plans")}</a>
    <a class="ocultable" href="#ejemplos">{T("Ejemplos","Examples")}</a>
    <a class="ocultable" href="#contacto">{T("Contacto","Contact")}</a>
    <a class="idioma" href="{otro}" hreflang="{T("en","es")}" lang="{T("en","es")}">{T("EN","ES")}</a>
    <a class="btn btn-osc" href="#contacto">{T("Quiero mi web","Get my website")}</a>
  </div>
</div></nav>

<header class="wrap hero">
  <div class="rv">
    <span class="eyebrow">LR Agency · Creative &amp; Digital Studio</span>
    <h1>{T("Tu negocio merece su <em>propio espacio digital.</em>","Your business deserves its <em>own digital space.</em>")}</h1>
    <p class="sub">{T("Diseñamos webs desde cero para manicuristas, educadoras y marcas de belleza: tu estilo, tus servicios, reservas por WhatsApp y cobro con tarjeta si lo necesitas.","We design websites from scratch for nail techs, educators and beauty brands: your style, your services, WhatsApp bookings and card payments if you need them.")}</p>
    <div class="acciones">
      <a class="btn btn-osc" href="#contacto">{T("Quiero mi web","Get my website")}</a>
      <a class="btn btn-linea" href="{EJEMPLO}" target="_blank" rel="noopener">{T("Ver un ejemplo real ↗","See a real example ↗")}</a>
    </div>
    <p class="otro">{T(f'Otro ejemplo, distinto: <a href="{TIENDA}" target="_blank" rel="noopener">lrproline.com</a>, una tienda online ↗',f'Another, different example: <a href="{TIENDA}" target="_blank" rel="noopener">lrproline.com</a>, an online store ↗')}</p>
    <ul class="sellos">
      <li>{T("Lista en 5 días hábiles","Ready in 5 business days")}</li>
      <li>{T("Pago único por tu web","One-time payment")}</li>
      <li>{T("Sin plantillas","No templates")}</li>
      <li>{T("Dominio a tu nombre","Domain in your name")}</li>
    </ul>
    <div class="lanz">{T("Precio de lanzamiento para las 5 primeras clientas de cada plan","Launch pricing for the first 5 clients of each plan")}</div>
  </div>
  <div class="rv" style="position:relative;justify-self:center">
    <div class="telefono"><iframe src="{EJEMPLO}" title="{T("Ejemplo","Example")}: lillyreyes.com" loading="lazy"></iframe></div>
    <div class="etiqueta"><b>lillyreyes.com</b>{T("Plan Premium · desliza dentro ↕","Premium plan · scroll inside ↕")}</div>
  </div>
</header>

<div class="cinta-palabras" aria-hidden="true"><div class="pista">{pista}{pista}</div></div>

<section class="cifras" aria-label="{T("LR Agency en cifras","LR Agency in numbers")}"><div class="wrap"><ul>
  {"".join(f'<li class="rv"><b data-n="{n}" data-s="{s}">{n}{s}</b><strong>{h}</strong><span>{p}</span></li>' for n,s,h,p in cifras)}
</ul></div></section>

<section class="suave" aria-labelledby="t-publico"><div class="wrap">
  <div class="cabeza rv"><span class="eyebrow">{T("Para quién","Who it's for")}</span>
    <h2 id="t-publico">{T("Hecha para el mundo de la <em>belleza</em>","Made for the <em>beauty</em> world")}</h2>
    <p>{T("Nuestro enfoque son las uñas y la belleza, sin limitarnos a ese mercado.","Our focus is nails and beauty, but we don't stop there.")}</p></div>
  <div class="publico">
    {"".join(f'<div class="tarjeta rv"><div class="icono">{ICON[i]}</div><h3>{h}</h3><p>{p}</p></div>' for i,h,p in publico)}
  </div>
</div></section>

<section id="planes" aria-labelledby="t-planes"><div class="wrap">
  <div class="cabeza rv"><span class="eyebrow">{T("Planes","Plans")}</span>
    <h2 id="t-planes">{T("Elige tu plan. <em>Crece cuando quieras.</em>","Pick your plan. <em>Grow whenever you want.</em>")}</h2>
    <p>{T("Las tres opciones se entregan en 5 días hábiles y funcionan en teléfono, tablet y computadora.","All three are delivered in 5 business days and work on phones, tablets and computers.")}</p></div>
  <div class="planes">
    {"".join(plan_html(p) for p in planes)}
  </div>
  <div class="condiciones rv">
    <div><b>50% / 50%</b>{T("Anticipo para empezar y el resto antes de publicar.","Deposit to start, the rest before launch.")}</div>
    <div><b>{T("2 rondas","2 rounds")}</b>{T("De ajustes incluidas dentro de lo acordado.","Of changes included within scope.")}</div>
    <div><b>{T("Tu dominio","Your domain")}</b>{T("A tu nombre, con tu control y tu acceso.","In your name, under your control.")}</div>
    <div><b>{T("Instrucciones","Instructions")}</b>{T("Te enseñamos a manejar lo acordado.","We show you how to manage what we agreed.")}</div>
  </div>
  <p class="letra rv">{T("Los precios de lanzamiento son para las 5 primeras clientas de cada plan; después aplica el precio regular. Stripe está sujeto a su aprobación y comisiones; Apple Pay y Google Pay dependen de su disponibilidad. Dominio, alojamiento y servicios externos pueden tener costo propio: te lo explicamos antes de contratar.","Launch prices are for the first 5 clients of each plan; after that, regular prices apply. Stripe is subject to its approval and fees; Apple Pay and Google Pay depend on availability. Domain, hosting and outside services may have their own cost: we explain it before you sign.")}</p>
  <div class="mant rv"><b>$100</b><p>{T("<strong>Mantenimiento cuando lo necesites.</strong> Cada cambio menor (textos, precios, fotos, servicios o contacto) cuesta $100. Páginas nuevas, funciones o rediseños se cotizan aparte.","<strong>Maintenance when you need it.</strong> Each minor change (copy, prices, photos, services or contact) is $100. New pages, features or redesigns are quoted separately.")}</p></div>
</div></section>

<section class="suave" aria-labelledby="t-crece"><div class="wrap">
  <div class="cabeza rv"><span class="eyebrow">{T("Tu web crece contigo","Your site grows with you")}</span>
    <h2 id="t-crece">{T("Empieza hoy, <em>sube de plan</em> mañana","Start today, <em>upgrade</em> tomorrow")}</h2>
    <p>{T("Si pasas a un plan superior, pagas solo la diferencia.","If you move up a plan, you only pay the difference.")}</p></div>
  <div class="crece">
    <div class="rv">
      <table>
        <thead><tr><th>{T("Cambio de plan","Plan change")}</th><th>{T("Con precio de lanzamiento","At launch price")}</th></tr></thead>
        <tbody>
          <tr><td>Essential → Professional</td><td class="num">$200</td></tr>
          <tr><td>Professional → Premium</td><td class="num">$200</td></tr>
          <tr><td>Essential → Premium</td><td class="num">$400</td></tr>
        </tbody>
      </table>
      <p class="aparte">{T("Con precios regulares la diferencia es $200, $400 y $600. Tienda online, academia virtual, área privada, reservas avanzadas, blog, otro idioma o automatizaciones se cotizan aparte.","At regular prices the difference is $200, $400 and $600. Online store, online academy, members area, advanced booking, blog, another language or automations are quoted separately.")}</p>
    </div>
    <div class="tipos" id="ejemplos-tipos">
      {"".join(f'<div class="tipo rv"><h3>{c}</h3><p><b>{T("Para empezar:","To start:")}</b> {a}<br><b>{T("Después:","Later:")}</b> {b}</p></div>' for c,a,b in tipos)}
    </div>
  </div>
</div></section>

<section id="ejemplos" aria-labelledby="t-ejemplos"><div class="wrap">
  <div class="cabeza rv"><span class="eyebrow">{T("Ejemplos","Examples")}</span>
    <h2 id="t-ejemplos">{T("Webs reales, <em>hechas por nosotros</em>","Real sites, <em>built by us</em>")}</h2></div>
  <div class="ejemplos">
    <div class="real rv">
      <div class="captura"><img src="{pre}img/ejemplo-lillyreyes.webp" alt="{T("Portada de lillyreyes.com","Home page of lillyreyes.com")}" width="1200" height="750" loading="lazy"></div>
      <span class="eyebrow">{T("Plan Premium","Premium plan")}</span>
      <h3>lillyreyes.com</h3>
      <p>{T("Web de una educadora y manicurista con servicios, cursos, galería y pagos online.","Site for a nail educator and nail tech with services, courses, a gallery and online payments.")}</p>
      <a class="btn" href="{EJEMPLO}" target="_blank" rel="noopener">{T("Visitar la web ↗","Visit the site ↗")}</a>
    </div>
    <div class="real tienda rv">
      <span class="eyebrow">{T("Tienda online","Online store")}</span>
      <h3>lrproline.com</h3>
      <p>{T("Tienda de productos profesionales para uñas con catálogo por categorías, carrito, pago seguro, cuenta de cliente y versión en inglés.","Professional nail supply store with a catalog by category, a cart, secure checkout, customer accounts and an English version.")}</p>
      <a class="btn" href="{TIENDA}" target="_blank" rel="noopener">{T("Visitar la tienda ↗","Visit the store ↗")}</a>
    </div>
  </div>
</div></section>

<section class="suave" id="studio" aria-labelledby="t-studio"><div class="wrap studio">
  <div class="intro rv"><span class="eyebrow">Creative Studio</span>
    <h2 id="t-studio">{T("Antes de diseñar, <em>entendemos tu negocio</em>","Before we design, <em>we get to know your business</em>")}</h2>
    <p>{T("Nuestro Creative Studio nace de la experiencia práctica en uñas y belleza. Te ayudamos a que tu imagen, tus textos y tu forma de vender tengan coherencia. Se cotiza según tu proyecto.","Our Creative Studio comes from hands-on experience in nails and beauty. We help your image, your copy and the way you sell fit together. Quoted per project.")}</p>
    <div class="acciones"><a class="btn btn-linea" href="{wa(T("Hola, quiero saber más del Creative Studio.","Hi, I'd like to know more about the Creative Studio."))}" target="_blank" rel="noopener">{T("Pedir cotización","Request a quote")}</a></div>
  </div>
  <ul class="servicios">
    {"".join(f'<li class="rv"><b>{h}</b>{p}</li>' for h,p in studio)}
  </ul>
</div></section>

<section aria-labelledby="t-pasos"><div class="wrap">
  <div class="cabeza rv"><span class="eyebrow">{T("Cómo trabajamos","How we work")}</span>
    <h2 id="t-pasos">{T("Tu web en <em>5 días hábiles</em>","Your site in <em>5 business days</em>")}</h2></div>
  <div class="pasos">
    {"".join(f'<div class="paso rv"><h3>{h}</h3><p>{p}</p></div>' for h,p in pasos)}
  </div>
  <p class="plazo rv">{T("Los 5 días hábiles cuentan desde que recibimos tu anticipo, el cuestionario de inicio y tus materiales.","The 5 business days start once we have your deposit, the kickoff questionnaire and your materials.")}</p>
</div></section>

<section class="suave" id="contacto" aria-labelledby="t-contacto"><div class="wrap">
  <div class="cabeza rv"><span class="eyebrow">{T("Empecemos","Let's start")}</span>
    <h2 id="t-contacto">{T("Cuéntanos de tu negocio","Tell us about your business")}</h2>
    <p>{T("Responde lo que puedas. Al enviar, se abre WhatsApp con tus respuestas listas.","Answer what you can. When you send it, WhatsApp opens with your answers ready.")}</p></div>
  <form class="form rv" id="diagnostico" novalidate>
    <div class="dos">
      <div class="campo"><label for="f-nombre">{form_labels["nombre"]}</label><input type="text" id="f-nombre" name="nombre" autocomplete="name" required></div>
      <div class="campo"><label for="f-negocio">{form_labels["negocio"]}</label><input type="text" id="f-negocio" name="negocio"></div>
    </div>
    <fieldset class="campo"><legend>{form_labels["tipo"]}</legend><div class="opciones">{rad("tipo", tipos_val)}</div></fieldset>
    <div class="campo"><label for="f-plan">{form_labels["plan"]}</label>
      <select id="f-plan" name="plan">{"".join(f"<option>{v}</option>" for v in planes_val)}</select></div>
    <div class="campo"><label for="f-q1">{form_labels["q1"]}</label><input type="text" id="f-q1" name="q1"></div>
    <div class="campo"><label for="f-q2">{form_labels["q2"]}</label><input type="text" id="f-q2" name="q2"></div>
    <div class="campo"><label for="f-q3">{form_labels["q3"]}</label><input type="text" id="f-q3" name="q3"></div>
    <fieldset class="campo"><legend>{form_labels["q4"]}</legend><div class="opciones">{chk("q4", q4_val)}</div></fieldset>
    <fieldset class="campo"><legend>{form_labels["q5"]}</legend><div class="opciones">{chk("q5", q5_val)}</div></fieldset>
    <div class="campo"><label for="f-q6">{form_labels["q6"]}</label><textarea id="f-q6" name="q6"></textarea></div>
    <button class="btn btn-osc" type="submit">{T("Enviar por WhatsApp","Send on WhatsApp")}</button>
    <p class="privado">{T("No guardamos tus respuestas: se abren en tu WhatsApp y tú decides si las envías.","We don't store your answers: they open in your WhatsApp and you decide whether to send them.")}</p>
  </form>
</div></section>

<section aria-labelledby="t-faq"><div class="wrap">
  <div class="cabeza rv"><span class="eyebrow">{T("Preguntas","Questions")}</span><h2 id="t-faq">{T("Lo que más nos preguntan","What people ask most")}</h2></div>
  <div class="faq rv">
    {"".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q,a in faq)}
  </div>
</div></section>

{resenas}<div class="cierre rv">
  <span class="eyebrow">LR Agency</span>
  <h2>{T("Tu web, lista en 5 días hábiles.","Your website, ready in 5 business days.")}</h2>
  <p>{T("Escríbenos y te decimos qué plan te conviene.","Message us and we'll tell you which plan fits you.")}</p>
  <a class="btn" href="{wa(T("Hola, quiero información sobre las webs.","Hi, I'd like information about your websites."))}" target="_blank" rel="noopener">{T("Escribir por WhatsApp","Message us on WhatsApp")}</a>
</div>

<a class="wa-flota" href="{wa(T("Hola, quiero información sobre las webs.","Hi, I'd like information about your websites."))}" target="_blank" rel="noopener" aria-label="{T("Escribir por WhatsApp","Message us on WhatsApp")}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z"/></svg></a>

<footer>
  <img src="{pre}img/lr-agency.webp" alt="LR Agency · Creative &amp; Digital Studio" width="180" height="102" style="margin-bottom:14px">
  <p><a href="#planes">{T("Planes","Plans")}</a>·<a href="#studio">Creative Studio</a>·<a href="#contacto">{T("Contacto","Contact")}</a>·{resenas_pie}<a href="{T("pagar/","pay/")}">{T("Pagar","Pay")}</a>·<a href="{otro}" lang="{T("en","es")}">{T("English","Español")}</a></p>
  <p style="margin-top:10px">© 2026 LR Agency · Book With Roma</p>
</footer>

<script>
(function(){{
  var io = 'IntersectionObserver' in window ? new IntersectionObserver(function(es){{
    es.forEach(function(e){{ if(e.isIntersecting){{ e.target.classList.add('on'); io.unobserve(e.target); }} }});
  }},{{rootMargin:'0px 0px -8% 0px'}}) : null;
  document.querySelectorAll('.rv').forEach(function(el){{ io ? io.observe(el) : el.classList.add('on'); }});
  // Cifras: cuentan hasta su valor al entrar en pantalla. Sin JavaScript, o con «reducir movimiento», se ven fijas.
  var quieto = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (io && !quieto) {{
    var cu = new IntersectionObserver(function(es){{
      es.forEach(function(e){{
        if(!e.isIntersecting) return; cu.unobserve(e.target);
        var b = e.target, n = +b.getAttribute('data-n'), s = b.getAttribute('data-s') || '', t0 = null;
        (function paso(t){{ t0 = t0 || t; var k = Math.min(1, (t - t0) / 900), v = Math.round(n * (1 - Math.pow(1 - k, 3)));
          b.textContent = v + s; if(k < 1) requestAnimationFrame(paso); }})(performance.now());
      }});
    }}, {{threshold:.6}});
    document.querySelectorAll('.cifras b[data-n]').forEach(function(b){{ cu.observe(b); }});
  }}
  var L = {js_labels};
  var f = document.getElementById('diagnostico');
  f.addEventListener('submit', function(ev){{
    ev.preventDefault();
    var n = f.nombre.value.trim();
    if(!n){{ f.nombre.focus(); f.nombre.setAttribute('aria-invalid','true'); return; }}
    var lines = [{json.dumps(saludo, ensure_ascii=False)}, ''];
    function add(k, v){{ if(v) lines.push('• ' + L[k] + ' ' + v); }}
    add('nombre', n); add('negocio', f.negocio.value.trim());
    var t = f.querySelector('input[name=tipo]:checked'); add('tipo', t && t.value);
    add('plan', f.plan.value);
    ['q1','q2','q3'].forEach(function(k){{ add(k, f[k].value.trim()); }});
    ['q4','q5'].forEach(function(k){{
      add(k, Array.prototype.map.call(f.querySelectorAll('input[name='+k+']:checked'), function(i){{return i.value}}).join(', '));
    }});
    add('q6', f.q6.value.trim());
    var url = 'https://wa.me/{WA}?text=' + encodeURIComponent(lines.join('\\n'));
    var w = window.open(url, '_blank'); if(w){{ w.opener = null; }} else {{ location.href = url; }}
  }});
}})();
</script>
{resenas_js}</body>
</html>
'''
    return html


def build_pagar(L):
    """Página de pagos: /pagar/ (español) y /en/pay/ (inglés)."""
    es = L == "es"
    T = (lambda a, b: a if es else b)
    pre = "../" if es else "../../"
    inicio = "../"
    otro = "../en/pay/" if es else "../../pagar/"
    base = f"https://{DOMINIO}/"

    def boton(concepto, texto, clase, pedir):
        if PAGO_API:
            return f'<button class="btn {clase} btn-pagar" type="button" data-concepto="{concepto}" data-wa="{wa(pedir)}">{texto}</button>'
        return f'<a class="btn {clase}" href="{wa(pedir)}" target="_blank" rel="noopener">{texto}</a>'

    def tarjeta(n, dest):
        total = PRECIO[n][1]; m = mitad(total); k = n.lower()
        cinta = f'<span class="cinta">{T("Como lillyreyes.com","Like lillyreyes.com")}</span>' if dest else ""
        b1 = boton(f"{k}-anticipo", T(f"Pagar anticipo · {m}", f"Pay deposit · {m}"), "btn-osc",
                   T(f"Hola, quiero pagar el anticipo del plan {n} ({m}).", f"Hi, I'd like to pay the {n} plan deposit ({m})."))
        b2 = boton(f"{k}-final", T(f"Pagar el 50% final · {m}", f"Pay final 50% · {m}"), "btn-linea",
                   T(f"Hola, quiero pagar el 50% final del plan {n} ({m}).", f"Hi, I'd like to pay the final 50% of the {n} plan ({m})."))
        clase = "plan pago dest" if dest else "plan pago"
        return f"""<article class="{clase} rv" id="{k}">{cinta}
        <h3>{n}</h3>
        <div class="precio">{total} <small>{T("en total","total")}</small></div>
        <p class="nota">{T("50% para empezar y 50% antes de publicar","50% to start, 50% before launch")}</p>
        <div class="botones">{b1}{b2}</div>
      </article>"""

    mejoras = [("essential-professional", "Essential → Professional", "$200"),
               ("professional-premium", "Professional → Premium", "$200"),
               ("essential-premium", "Essential → Premium", "$400")]
    filas = "".join(
        f'<tr><td>{k}</td><td class="num">{v}</td><td>'
        + boton(c, T("Pagar", "Pay"), "btn-linea",
                T(f"Hola, quiero pagar la mejora {k} ({v}).", f"Hi, I'd like to pay the {k} upgrade ({v})."))
        + '</td></tr>' for c, k, v in mejoras)
    pedir_otro = T("Hola, quiero pagar un monto que acordamos.", "Hi, I'd like to pay an amount we agreed on.")
    if PAGO_API:
        b_otro = (f'<label class="monto"><span>{T("Monto en USD","Amount in USD")}</span>'
                  f'<input type="number" id="monto" min="1" max="10000" step="1" inputmode="numeric" placeholder="100"></label>'
                  + boton("otro", T("Pagar este monto", "Pay this amount"), "btn-osc", pedir_otro))
    else:
        b_otro = boton("otro", T("Pagar otro monto", "Pay another amount"), "btn-osc", pedir_otro)
    entrevista = "../entrevista/" if es else "../../entrevista/"
    contrato_url = (f"../contrato/{CONTRATO}/" if es else f"../../contrato/{CONTRATO}/")
    campo_negocio = (f'''<div class="pago-datos rv">
    <p class="pago-datos-tit">{T("Información y confirmación del proyecto","Project information and confirmation")}</p>
    <p class="pago-sub">{T("Información del cliente","Client information")}</p>
    <div class="dos">
      <div class="campo"><label for="nombre-pago">{T("Nombre completo *","Full name *")}</label><input type="text" id="nombre-pago" autocomplete="name" maxlength="100" placeholder="{T("Ingresa tu nombre y apellidos.","Enter your first and last name.")}"></div>
      <div class="campo"><label for="negocio-pago">{T("Nombre comercial o de tu marca","Business or brand name")}</label><input type="text" id="negocio-pago" autocomplete="organization" maxlength="100" placeholder="{T("Escribe el nombre de tu negocio o marca.","Enter your business or brand name.")}"></div>
    </div>
    <div class="dos">
      <div class="campo"><label for="conocio-pago">{T("¿Cómo nos conociste?","How did you hear about us?")} <span>{T("(opcional)","(optional)")}</span></label><select id="conocio-pago"><option value="">{T("Elige una opción","Choose an option")}</option><option value="recomendacion">{T("Me recomendó alguien","Someone recommended you to us")}</option><option value="instagram">Instagram</option><option value="facebook">Facebook</option><option value="tiktok">TikTok</option><option value="google">Google</option><option value="otro">{T("Otro","Other")}</option></select></div>
      <div class="campo" id="campo-recomienda" hidden><label for="recomienda-pago">{T("¿Quién te recomendó?","Who recommended us?")}</label><input type="text" id="recomienda-pago" maxlength="60" placeholder="{T("Nombre de la persona","Their name")}"></div>
    </div>
    <p class="pago-sub">{T("Confirmación y autorizaciones","Confirmation and authorizations")}</p>
    <label class="acepto"><input type="checkbox" id="acepto-contrato"> <span>{T(f'He leído y acepto el <a href="{contrato_url}" target="_blank" rel="noopener">Contrato de Servicios de LR AGENCY – Versión {CONTRATO[1:]}</a>. *', f'I have read and accept the <a href="{contrato_url}" target="_blank" rel="noopener">LR AGENCY Service Contract – Version {CONTRATO[1:]}</a> (in Spanish). *')}</span></label>
    <details class="leer-mas"><summary>{T("Leer más","Read more")}</summary><p>{T(f'He leído y acepto los términos y condiciones establecidos en el <a href="{contrato_url}" target="_blank" rel="noopener">Contrato de Servicios de LR AGENCY – Versión {CONTRATO[1:]}</a>. Esta aceptación es obligatoria para continuar con el proceso de pago.', f'I have read and accept the terms and conditions set out in the <a href="{contrato_url}" target="_blank" rel="noopener">LR AGENCY Service Contract – Version {CONTRATO[1:]}</a>. This acceptance is required to continue with the payment.')}</p></details>
    <label class="acepto"><input type="checkbox" id="permiso-grabacion"> <span>{T("Autorizo el uso de contenido con fines promocionales. (Opcional)","I authorize the use of content for promotional purposes. (Optional)")}</span></label>
    <details class="leer-mas"><summary>{T("Leer más","Read more")}</summary><p>{T("Autorizo a LR AGENCY a documentar y compartir fragmentos del proceso de desarrollo de mi proyecto, así como a utilizar el resultado final en su portafolio, redes sociales y materiales promocionales, de acuerdo con lo establecido en el apartado 15 del contrato.","I authorize LR AGENCY to document and share parts of the development process of my project, and to use the final result in its portfolio, social media and promotional materials, as set out in section 15 of the contract.")}</p></details>
    <p class="nota-datos">{T("Tu aceptación del contrato quedará registrada junto con la transacción. Recibirás una confirmación de pago y los detalles correspondientes en tu correo electrónico.","Your acceptance of the contract will be recorded with the transaction. You will receive a payment confirmation and the details by email.")}</p>
  </div>''') if PAGO_API else ""
    msg_falta = T("Escribe tu nombre y marca la casilla del contrato para pagar.", "Enter your name and tick the contract box to pay.")
    msg_entrevista = T("El siguiente paso es la entrevista de tu web: 5 a 10 minutos para contarnos de tu negocio.",
                       "Next step: the interview for your website, 5 to 10 minutes about your business (in Spanish).")
    btn_entrevista = T("Rellenar la entrevista", "Fill in the interview")
    msg_ok = T("¡Pago recibido! Te llega el recibo por email. Escríbenos por WhatsApp y empezamos.",
               "Payment received! Your receipt is on its way by email. Message us on WhatsApp and we'll get started.")
    msg_err = T("No se pudo abrir el pago. Te llevamos a WhatsApp para ayudarte.",
                "We couldn't open the payment. We'll take you to WhatsApp to help.")
    msg_monto = T("Escribe el monto que acordamos, en dólares.", "Enter the amount we agreed on, in dollars.")
    msg_abriendo = T("Abriendo pago seguro…", "Opening secure checkout…")

    return f"""<!DOCTYPE html>
<html lang="{L}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{T("Pagar tu web · LR Agency","Pay for your website · LR Agency")}</title>
<meta name="description" content="{T("Paga con tarjeta el anticipo o el resto de tu web de LR Agency, con Stripe.","Pay your LR Agency website deposit or balance by card, through Stripe.")}">
<meta name="robots" content="noindex">
<link rel="canonical" href="{base}{T("pagar/","en/pay/")}">
<link rel="alternate" hreflang="es" href="{base}pagar/">
<link rel="alternate" hreflang="en" href="{base}en/pay/">
<meta name="theme-color" content="#F8F5F0">
<link rel="icon" type="image/png" href="{pre}img/favicon.png">
<link rel="apple-touch-icon" href="{pre}img/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700&family=Playfair+Display:ital,wght@0,500;0,600;1,500;1,600&display=swap">
<link rel="stylesheet" href="{pre}css/estilo.css?v=11">
<script>document.documentElement.classList.add('js')</script>
<script>{REF_JS}</script>
</head>
<body>

<nav aria-label="{T("Principal","Main")}"><div class="wrap">
  <a class="marca" href="{inicio}"><img src="{pre}img/lr-monograma.webp" alt="" width="36" height="27">LR Agency <small>· {T("Webs a medida","Custom websites")}</small></a>
  <div class="menu">
    <a class="ocultable" href="{inicio}#planes">{T("Planes","Plans")}</a>
    <a class="idioma" href="{otro}" hreflang="{T("en","es")}" lang="{T("en","es")}">{T("EN","ES")}</a>
    <a class="btn btn-osc btn-contacto" href="{wa(T("Hola, tengo una pregunta sobre mi pago.","Hi, I have a question about my payment."))}" target="_blank" rel="noopener">{T("Contactar con nuestro equipo","Contact our team")}</a>
  </div>
</div></nav>

<section aria-labelledby="t-pagar"><div class="wrap">
  <div class="aviso-pago" id="aviso-pago" hidden><p>{msg_ok}</p><div id="aviso-entrevista" hidden><p>{msg_entrevista}</p><a class="btn btn-osc" id="ir-entrevista" href="{entrevista}">{btn_entrevista}</a></div></div>
  <div class="cabeza rv"><span class="eyebrow">{T("Pagos","Payments")}</span>
    <h1 id="t-pagar" class="h-pago">{T("Pago seguro <em>con Stripe</em>","Secure payment <em>with Stripe</em>")}</h1>
    <p>{T("Realiza tu pago de forma segura a través de Stripe. Según lo acordado para tu proyecto, podrás efectuar el pago inicial del 50 % para dar comienzo al desarrollo o completar el 50 % restante antes de la publicación de tu página web.","Make your payment securely through Stripe. As agreed for your project, you can make the initial 50% payment to start development, or complete the remaining 50% before your website goes live.")}</p></div>
  {campo_negocio}
  <div class="planes">
    {tarjeta("Essential", False)}{tarjeta("Professional", False)}{tarjeta("Premium", True)}
  </div>
  <p class="letra rv">{T("Precios de lanzamiento para las 5 primeras clientas de cada plan. Pagas con tarjeta, Apple Pay o Google Pay en la página segura de Stripe y recibes el recibo en tu email. Los 5 días hábiles de trabajo cuentan desde que recibimos tu anticipo, el cuestionario de inicio y tus materiales (textos, fotos, logo y precios).","Launch prices for the first 5 clients of each plan. You pay by card, Apple Pay or Google Pay on Stripe's secure checkout, and your receipt arrives by email. The 5 business days start once we have your deposit, the kickoff questionnaire and your materials (copy, photos, logo and prices).")}</p>
</div></section>

<section class="suave" aria-labelledby="t-mejoras"><div class="wrap">
  <div class="cabeza rv"><span class="eyebrow">{T("Mejoras y otros pagos","Upgrades and other payments")}</span>
    <h2 id="t-mejoras">{T("Sube de plan <em>o paga lo acordado</em>","Upgrade <em>or pay what we agreed</em>")}</h2></div>
  <div class="pagos-extra">
    <div class="rv">
      <table>
        <thead><tr><th>{T("Cambio de plan","Plan change")}</th><th>{T("Precio","Price")}</th><th></th></tr></thead>
        <tbody>{filas}</tbody>
      </table>
    </div>
    <div class="mant rv"><div><p>{T("<strong>Otro pago acordado.</strong> Mantenimiento, Creative Studio o cualquier monto que acordamos contigo por WhatsApp: escribes tú el monto.","<strong>Another agreed payment.</strong> Maintenance, Creative Studio or any amount we agreed on WhatsApp: you enter the amount.")}</p>{b_otro}</div></div>
  </div>
</div></section>

<footer>
  <img src="{pre}img/lr-agency.webp" alt="LR Agency · Creative &amp; Digital Studio" width="180" height="102" style="margin-bottom:14px">
  <p><a href="{inicio}">{T("Inicio","Home")}</a>·<a href="{inicio}#planes">{T("Planes","Plans")}</a>·<a href="{otro}" lang="{T("en","es")}">{T("English","Español")}</a></p>
  <p style="margin-top:10px">© 2026 LR Agency · Book With Roma</p>
</footer>

<script>
(function(){{
  var io = 'IntersectionObserver' in window ? new IntersectionObserver(function(es){{
    es.forEach(function(e){{ if(e.isIntersecting){{ e.target.classList.add('on'); io.unobserve(e.target); }} }});
  }},{{rootMargin:'0px 0px -8% 0px'}}) : null;
  document.querySelectorAll('.rv').forEach(function(el){{ io ? io.observe(el) : el.classList.add('on'); }});
  if (/[?&]pago=ok/.test(location.search)) {{
    document.getElementById('aviso-pago').hidden = false;
    var ult = {{}}; try {{ ult = JSON.parse(localStorage.getItem('lr_pago') || '{{}}'); }} catch (e) {{}}
    if (/-anticipo$/.test(ult.concepto || '')) {{
      document.getElementById('aviso-entrevista').hidden = false;
      if (ult.negocio) document.getElementById('ir-entrevista').href = {json.dumps(entrevista)} + '?negocio=' + encodeURIComponent(ult.negocio);
    }}
  }}
  var co = document.getElementById('conocio-pago'), qr = document.getElementById('recomienda-pago');
  if (co) {{
    var verQuien = function(){{ document.getElementById('campo-recomienda').hidden = co.value !== 'recomendacion'; }};
    co.onchange = verQuien;
    var ref = ''; try {{ ref = localStorage.getItem('lr_ref') || ''; }} catch (e) {{}}
    if (ref) {{ co.value = 'recomendacion'; qr.value = ref; }}
    verQuien();
  }}
  var API = {json.dumps(PAGO_API)};
  document.querySelectorAll('.btn-pagar').forEach(function(b){{
    b.onclick = function(){{
      var datos = {{concepto: b.dataset.concepto, idioma: {json.dumps(L)}}};
      if (b.dataset.concepto === 'otro') {{
        var m = document.getElementById('monto'), v = parseInt(m.value, 10);
        if (!(v >= 1 && v <= 10000)) {{ alert({json.dumps(msg_monto, ensure_ascii=False)}); m.focus(); return; }}
        datos.monto = v;
      }}
      var nom = document.getElementById('nombre-pago'), n = document.getElementById('negocio-pago'), ac = document.getElementById('acepto-contrato');
      if (!nom.value.trim() || !ac.checked) {{ alert({json.dumps(msg_falta, ensure_ascii=False)}); (nom.value.trim() ? ac : nom).focus(); return; }}
      datos.nombre = nom.value.trim(); datos.negocio = n.value.trim();
      datos.contrato = {json.dumps(CONTRATO)}; datos.permiso = document.getElementById('permiso-grabacion').checked;
      if (co && co.value) {{ datos.conocio = co.value; if (co.value === 'recomendacion') datos.recomienda = qr.value.trim(); }}
      try {{ localStorage.setItem('lr_pago', JSON.stringify({{concepto: datos.concepto, negocio: n ? n.value.trim() : ''}})); }} catch (e) {{}}
      var t = b.textContent; b.disabled = true; b.textContent = {json.dumps(msg_abriendo, ensure_ascii=False)};
      fetch(API, {{method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify(datos)}})
        .then(function(r){{ return r.json(); }})
        .then(function(d){{ if (!d.url) throw 0; location.href = d.url; }})
        .catch(function(){{ b.disabled = false; b.textContent = t; alert({json.dumps(msg_err, ensure_ascii=False)}); location.href = b.dataset.wa; }});
    }};
  }});
}})();
</script>
</body>
</html>
"""


def build_moderar():
    """Página privada (sin indexar) para aprobar o rechazar una reseña desde el enlace del correo. Sirve a las dos webs."""
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Revisar reseña · LR Agency</title>
<meta name="robots" content="noindex,nofollow">
<meta name="referrer" content="no-referrer">
<meta name="theme-color" content="#F8F5F0">
<link rel="icon" type="image/png" href="../../img/favicon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700&family=Playfair+Display:ital,wght@0,500;0,600;1,500;1,600&display=swap">
<link rel="stylesheet" href="../../css/estilo.css?v=13">
</head>
<body>
<main class="wrap moderar" data-api="{RESENAS_API}">
  <img class="logo-cuestionario" src="../../img/lr-agency.webp" alt="LR Agency" width="200" height="113">
  <span class="eyebrow">Reseñas</span>
  <h1>Revisar reseña</h1>
  <p class="mod-estado" id="mod-estado" role="status">Cargando…</p>
  <article class="mod-ficha" id="mod-ficha" hidden>
    <p class="mod-web">En <b id="mod-web"></b> · <span class="mod-pill" id="mod-pill"></span></p>
    <p class="mod-estrellas" id="mod-estrellas"></p>
    <blockquote id="mod-texto"></blockquote>
    <p class="mod-autor"><b id="mod-nombre"></b> · <span id="mod-usuario"></span></p>
    <a class="btn btn-linea" id="mod-perfil" target="_blank" rel="noopener noreferrer">Ver su perfil de Instagram ↗</a>
    <p class="res-nota">Mira el perfil antes de aprobar: la web solo comprueba que el usuario esté bien escrito, no que la cuenta sea de quien envió la reseña.</p>
    <div class="mod-botones">
      <button class="btn btn-osc" type="button" id="mod-aprobar">Aprobar y publicar</button>
      <button class="btn btn-linea" type="button" id="mod-rechazar">Rechazar</button>
    </div>
    <p class="res-nota" id="mod-ver" hidden><a id="mod-enlace">Ver la sección de reseñas en la web ↗</a></p>
  </article>
</main>
<script src="../../js/moderar.js?v=1" defer></script>
</body>
</html>
"""


os.makedirs(os.path.join(OUT, "en"), exist_ok=True)
os.makedirs(os.path.join(OUT, "pagar"), exist_ok=True)
os.makedirs(os.path.join(OUT, "en", "pay"), exist_ok=True)
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(build("es"))
open(os.path.join(OUT, "en", "index.html"), "w", encoding="utf-8").write(build("en"))
open(os.path.join(OUT, "pagar", "index.html"), "w", encoding="utf-8").write(build_pagar("es"))
open(os.path.join(OUT, "en", "pay", "index.html"), "w", encoding="utf-8").write(build_pagar("en"))
if RESENAS_API:
    os.makedirs(os.path.join(OUT, "resenas", "moderar"), exist_ok=True)
    open(os.path.join(OUT, "resenas", "moderar", "index.html"), "w", encoding="utf-8").write(build_moderar())
print("ok")
