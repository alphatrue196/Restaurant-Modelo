# 🍗 Sistema de Gestión Integral para Restaurantes y Pollerías ("El Brasero Criollo")

Un software de escritorio local moderno, modular y completo diseñado para la gestión operativa en tiempo real de restaurantes y pollerías gourmet. Construido con **Python 3.13**, **Flet Desktop (GUI)** y **SQLite** como motor relacional transaccional local.

---

## 🏗️ Arquitectura Modular del Proyecto

El sistema adopta una arquitectura desacoplada basada en capas (**MVC - Modelos, Servicios/Controladores, Vistas y Persistencia**), asegurando alta mantenibilidad, escalabilidad y separación de responsabilidades:

```
Restaurant/
├── database/                   # Capa de Persistencia y Base de Datos SQLite
│   ├── __init__.py
│   ├── connection.py          # Gestor de conexiones transaccionales y Row Factory
│   ├── schema.py              # Definición DDL de tablas relacionales e índices
│   └── seed_data.py           # Poblado inicial de roles, usuarios, mesas y carta
│
├── models/                     # Modelos de Dominio y Enums tipados (Dataclasses)
│   ├── __init__.py
│   ├── user.py                # Modelos User y Role
│   ├── table.py               # Modelo Table y Enum TableStatus
│   ├── product.py             # Modelos Category y Product
│   └── order.py               # Modelos Order, OrderItem, Payment y Enums de estados
│
├── services/                   # Lógica de Negocio y Reglas Operativas
│   ├── __init__.py
│   ├── auth_service.py        # Autenticación, gestión de usuarios y roles
│   ├── order_service.py       # Mesas, productos, pedidos y cálculo de comanda
│   ├── kitchen_service.py     # Flujo KDS, control de tiempos y estados de preparación
│   ├── billing_service.py     # Cobro de cuentas, correlativos, vuelto y arqueo de caja
│   └── printer_service.py     # Simulador de tiqueteras térmicas ESC/POS (cocina y caja)
│
├── controllers/                # Estado Global y Reactividad
│   ├── __init__.py
│   └── app_state.py           # Patrón Observador (Pub/Sub) y sesión activa
│
├── views/                      # Interfaz Gráfica de Usuario (Flet Desktop)
│   ├── __init__.py
│   ├── theme.py               # Tokens de diseño, paleta cromática y estilos
│   ├── login_view.py          # Pantalla de Login con accesos rápidos para demo
│   ├── nav_bar.py             # Barra de navegación superior con control de roles
│   ├── waiter_view.py         # Plano de mesas y constructor interactivo de pedidos
│   ├── kitchen_view.py        # Pantalla de Cocina (KDS) y tiquetera de comanda
│   ├── cashier_view.py        # Terminal de caja, liquidación, formas de pago y arqueo
│   └── admin_view.py          # Panel de administración de usuarios y seguridad
│
├── utils/                      # Utilidades y Seguridad Criptográfica
│   ├── __init__.py
│   └── security.py            # Hashing con PBKDF2-HMAC-SHA256 y generación de salt
│
├── assets/                     # Recursos y almacenamiento local
│   └── receipts/              # Archivos de tickets y comprobantes impresos (.txt)
│
├── main.py                     # Punto de entrada de la aplicación de escritorio
├── requirements.txt            # Dependencias del proyecto
└── README.md                   # Documentación técnica completa
```

---

## 🗄️ Esquema Relacional de Base de Datos (SQLite)

El archivo `restaurant.db` se inicializa y autoverifica en el arranque con integridad referencial activa (`PRAGMA foreign_keys = ON`):

1. **`roles`**: Catálogo de perfiles (`Administrador`, `Cajero`, `Mesero`, `Cocinero`).
2. **`usuarios`**: Cuentas de usuario con hash seguro `PBKDF2-SHA256` y salt único de 16 bytes.
3. **`mesas`**: 12 mesas distribuidas por zonas (*Salón Principal*, *Terraza*, *Barra*, *Salón VIP*), con estados: `LIBRE`, `OCUPADA`, `CUENTA_PEDIDA`, `RESERVADA`.
4. **`categorias`**: Familias de la carta (*Pollos a la Brasa*, *Parrillas y Combos*, *Guarniciones y Piques*, *Bebidas y Refrescos*, *Postres*).
5. **`productos`**: Carta gastronómica completa con precios unitarios, descripciones y disponibilidad.
6. **`pedidos`**: Comandas con correlativo único (`PED-YYYYMMDD-HHMMSS`), mozo responsable, mesa asignada, estado de pedido (`EN_PROCESO`, `PAGADO`, `CANCELADO`) y estado de cocina (`PENDIENTE`, `EN_PREPARACION`, `LISTO`, `ENTREGADO`).
7. **`detalle_pedidos`**: Relación de ítems por comanda, cantidades, precios unitarios, subtotales y notas específicas para cocina (ej. *"papas bien doradas", "pecho y pierna", "sin ensalada"*).
8. **`pagos`**: Transacciones de cobro con correlativo fiscal (`B001-000001`, `F001-000001`, `T001-000001`), tipo de comprobante, método de pago (`EFECTIVO`, `TARJETA`, `YAPE`, `PLIN`, `TRANSFERENCIA`), monto recibido, vuelto y fecha/hora exacta.

---

## 💻 Módulos del Sistema

### 1. Autenticación y Control de Usuarios
- **Login moderno** con validación contra contraseñas salteadas.
- **Botones de acceso rápido** (Demo Chips) en la pantalla de bienvenida para alternar instantáneamente entre los roles sin memorizar claves.
- **Panel de Administración**:
  - Registro de nuevos usuarios con asignación de roles.
  - Edición de colaboradores y reseteo seguro de contraseña.
  - Activación/desactivación de cuentas (con salvaguarda para impedir que el administrador se desactive a sí mismo).

### 2. Módulo de Toma de Pedidos (Meseros)
- **Plano visual de mesas** con indicadores de estado en tiempo real (Verde = Libre, Rojo = Ocupada con importe actual). Unicidad garantizada sin duplicados.
- **Gestión Inteligente de Adicionales**: Si una mesa ya tiene una comanda activa, añadir ítems adicionales los consolida en la misma cuenta y recalcula automáticamente los importes sin duplicar mesas.
- **Cancelación y Descarte**:
  - Eliminación instantánea de ítems individuales del carrito (icono papelera o botón `-`).
  - Botón **"Vaciar Comanda"** para descartar todo el borrador en un solo clic.
  - Botón **"Cancelar Pedido / Liberar Mesa"** desde la vista de cuenta activa para anular pedidos y desocupar mesas erróneas.
- **Constructor de pedidos (POS)**:
  - Filtrado ágil por categorías y buscador en tiempo real.
  - Panel lateral de comanda con ajuste de cantidades (+ / -), eliminación y notas por plato.
  - Cálculo automático de subtotal, I.G.V. (18%) y total a pagar.
  - Envío directo a cocina: bloquea la mesa a estado `OCUPADA` y emite la comanda automáticamente.

### 3. Pantalla de Cocina (Kitchen Display System - KDS)
- Panel estilo KDS que organiza pedidos por orden de llegada (FIFO).
- Métricas en la cabecera: cantidad de pedidos *Pendientes*, *En Preparación* y *Listos para Servir*.
- **Transición de estados interactiva**:
  - `[PENDIENTE]` ➔ Botón *Iniciar Preparación*.
  - `[EN PREPARACIÓN]` ➔ Botón *Marcar Listo*.
  - `[LISTO]` ➔ Botón *Marcar Entregado*.
- **Simulador de Tiquetera Térmica (ESC/POS 80mm)**: Vista previa con tipografía monospace y guardado del ticket de cocina en disco en `assets/receipts/comanda_*.txt`.

### 4. Módulo de Caja y Facturación (Cajeros)
- **Cuentas Abiertas**: Selección de mesas con consumo activo pendiente de pago.
- **Desglose de cuenta**: Detalle de platos, precios y cálculo tributario.
- **Emisión de Comprobantes**: Boleta de Venta Electrónica, Factura o Ticket.
- **Múltiples Formas de Pago**:
  - Efectivo: Botones de denominación rápida (S/ 20, S/ 50, S/ 100, S/ 200, Exacto) y cálculo automático del vuelto.
  - Tarjeta de Crédito/Débito.
  - Billeteras Móviles (Yape / Plin).
  - Transferencia Bancaria.
- **Cierre y liberación**: El cobro libera automáticamente la mesa a estado `LIBRE` y notifica a las demás pantallas.
- **Historial y Arqueo del Día con Exportación**:
  - Resumen de caja con recaudación en efectivo, tarjeta y billeteras digitales.
  - **Exportar a Microsoft Excel (.xlsx)**: Genera libros estilizados con formato de moneda, cabeceras profesionales y fórmulas de totales en `assets/exports/`.
  - **Exportar a Documento PDF (.pdf)**: Genera reportes vectoriales en orientación horizontal con diseño editorial listos para imprimir o archivar.
  - Acceso directo para abrir los archivos exportados con un clic.

---

## 🔑 Credenciales Predeterminadas para Pruebas

| Rol | Usuario | Contraseña | Vistas Accesibles |
| :--- | :--- | :--- | :--- |
| **Administrador** | `admin` | `admin123` | **Acceso total**: Mesas, Cocina, Caja y Administración |
| **Mesero** | `mesero` | `mozo123` | Plano de Mesas y Toma de Comandas |
| **Cocinero** | `cocina` | `cocina123` | Pantalla de Cocina (KDS) y Tiquetera |
| **Cajero** | `cajero` | `caja123` | Caja, Facturación, Emisión de Tickets y Arqueo |

---

## 🚀 Requisitos e Instalación en Entorno Virtual

El proyecto cuenta con su propio entorno virtual aislado (`.venv`) con Python 3.13 y todas las dependencias instaladas.

### 1. Ejecución Rápida (1 Clic)
- En **Windows CMD**: Haz doble clic en [`run.bat`](file:///c:/Users/Abraham/Desktop/Restaurant/run.bat) o ejecuta:
  ```cmd
  run.bat
  ```
- En **PowerShell**:
  ```powershell
  .\run.ps1
  ```

### 2. Activación Manual del Entorno Virtual

Si prefieres activarlo manualmente en tu terminal:

**En PowerShell:**
```powershell
# 1. Activar el entorno virtual
.\.venv\Scripts\Activate.ps1

# 2. Ejecutar la aplicación
python main.py
```

**En Símbolo del Sistema (CMD):**
```cmd
:: 1. Activar el entorno virtual
.venv\Scripts\activate.bat

:: 2. Ejecutar la aplicación
python main.py
```

### 3. Reinstalación de Dependencias (si fuera necesario)
```powershell
.\.venv\Scripts\pip.exe install -r requirements.txt
```

---

## 📦 Aplicación Ejecutable (.exe) para cualquier PC

El proyecto incluye la aplicación empaquetada como un **ejecutable autónomo para Windows (`.exe`)** que **no requiere Python, ni librerías, ni configuraciones adicionales** en la computadora de destino:

### 📁 Ubicación del Ejecutable
- **Directorio:** [`dist/`](file:///c:/Users/Abraham/Desktop/Restaurant/dist)
- **Ejecutable:** [`dist/ElBraseroCriollo.exe`](file:///c:/Users/Abraham/Desktop/Restaurant/dist/ElBraseroCriollo.exe)
- **Base de Datos:** [`dist/restaurant.db`](file:///c:/Users/Abraham/Desktop/Restaurant/dist/restaurant.db)

### 💻 Cómo llevar y ejecutar en cualquier PC:
1. Copia la carpeta `dist` (o los dos archivos `ElBraseroCriollo.exe` y `restaurant.db`) a una memoria USB o a cualquier computadora con Windows (10/11, 64-bit).
2. Haz **doble clic en `ElBraseroCriollo.exe`**.
3. ¡Listo! La aplicación abre su interfaz gráfica en modo pantalla completa/escritorio con su propio icono de fuego/brasero y tema oscuro.
4. Si copias solo el archivo `ElBraseroCriollo.exe` a una PC nueva sin la base de datos, el sistema creará automáticamente una base de datos nueva y precargará todos los usuarios (`admin`, `mesero`, `cajero`, `cocina`), mesas, categorías y productos de la carta.

### 🔨 Cómo recompilar el ejecutable si realizas cambios:
- Haz doble clic en [`build_exe.bat`](file:///c:/Users/Abraham/Desktop/Restaurant/build_exe.bat).
- El script compilará automáticamente el proyecto y dejará el `.exe` actualizado en la carpeta `dist`.

