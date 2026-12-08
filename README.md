# Family Glock – Pesca (Vercel + sistema de keys)

```
vercel (online)                         PC del jugador (local/)
├── public/index.html   panel  ───────► panel_server.py (127.0.0.1:8420) ──► main.py (bot)
├── public/admin.html   generador de keys         │
└── api/*               activar / validar  ◄──────┘  valida la key antes de arrancar
```

El bot (captura de pantalla + teclas) **no puede correr en Vercel**: necesita la
pantalla y el teclado de quien juega. Por eso la carpeta `local/` sigue en la PC.
Vercel aloja el panel, la API de keys y el generador.

## 1. Subir a Vercel

1. Subí esta carpeta a un repo de GitHub (o usá `npx vercel` desde aquí).
   La carpeta `local/` no hace falta en Vercel pero no molesta.
2. En Vercel: **Import Project** → elegí el repo.
3. En el proyecto: **Storage → Create / Marketplace → Upstash Redis** (plan gratis)
   y conectalo al proyecto. Vercel agrega solo las variables de la base de datos.
4. **Settings → Environment Variables**, agregá:
   - `ADMIN_PASSWORD` → tu contraseña del generador (larga).
   - `SESSION_SECRET` → un texto aleatorio largo (opcional pero recomendado).
5. **Redeploy**.

Páginas:
- `https://TU-PROYECTO.vercel.app/` → panel de los usuarios
- `https://TU-PROYECTO.vercel.app/admin` → generador de keys (solo vos)

## 2. Configurar el bot local

Editá `local/license_config.py` y poné tu URL de Vercel. Después entregá a tus
clientes **solo la carpeta `local/`**. Ellos hacen doble clic en `Panel_Web.bat`,
se abre tu panel online, ponen la key y ya pueden iniciar/calibrar.

## 3. Cómo funciona "una sola vez"

- Cada key se **liga a la primera PC** que la activa (hash del MachineGuid de Windows).
- Si otra PC la usa → "Esta key ya está en uso en otra PC".
- La misma PC puede abrir el bot todas las veces que quiera.
- La activación es atómica (script Lua en Redis): dos PCs a la vez no pueden ganar las dos.
- En `/admin` podés **Revocar**, **Liberar PC** (si el cliente cambia de equipo), **Restaurar** o **Borrar**.
- El bot valida online al iniciar: una key revocada deja de funcionar en el próximo arranque.

## Límites honestos

- La verificación vive en código Python que está en la PC del cliente; alguien con
  conocimientos podría editarlo y saltarla. Para dificultarlo, empaquetá `local/`
  con PyInstaller/Nuitka en vez de entregar los `.py`.
- El panel online habla con `127.0.0.1:8420`. Chrome/Edge pueden preguntar la
  primera vez si permitís el acceso a la red local: hay que aceptar.
- Intentos de login y activación tienen límite por IP (anti fuerza bruta).
