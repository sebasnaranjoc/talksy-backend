-- =============================================================================
--  Talksy — mazo "Angular (entrevista mid-junior)"
-- =============================================================================
--  Contenido opcional, como 03: no hace falta para que la aplicación funcione.
--
--      psql -U talksy -d talksy -f sql/04_deck_angular_mid_junior.sql
--
--  O en pgAdmin: Query Tool sobre `talksy` → Abrir archivo → F5.
--
--  Idempotente: el mazo se busca por (usuario, nombre) y cada tarjeta por
--  (mazo, anverso). Relanzarlo no duplica nada ni pisa tus ediciones.
--
--  Los textos van entre $t$...$t$ (dollar quoting) en vez de comillas simples
--  porque casi todas las respuestas llevan código con comillas: providedIn:
--  'root', paramMap.get('id')… Con comillas simples habría que duplicarlas una
--  a una y basta un despiste para romper el script entero.
--
--  Nivel mid-junior: se asume que sabe montar un componente y consumir una API,
--  y se pregunta por el porqué (detección de cambios, RxJS, señales, DI).
--  Angular 17-19: cuando la API antigua y la nueva conviven, aparecen las dos,
--  porque en una entrevista real te pueden preguntar por cualquiera.
-- =============================================================================

BEGIN;

INSERT INTO decks (user_id, name, description, color)
SELECT users.id,
       'Angular (entrevista mid-junior)',
       'Preguntas técnicas de Angular 17-19 para entrevistas de perfil mid-junior: componentes, DI, RxJS, señales, detección de cambios, formularios y routing.',
       '#ef4444'
FROM users
WHERE users.email = 'demo@talksy.dev'
ON CONFLICT (user_id, name) DO NOTHING;

WITH d AS (
    SELECT decks.id
    FROM decks JOIN users ON users.id = decks.user_id
    WHERE users.email = 'demo@talksy.dev'
      AND decks.name = 'Angular (entrevista mid-junior)'
)
INSERT INTO cards (deck_id, front, back, notes, tags)
SELECT d.id, c.front, c.back, c.notes, c.tags
FROM d,
     (VALUES

     -- ── Componentes y plantillas ────────────────────────────────────────
     ($t$¿Qué diferencia hay entre un componente y una directiva?$t$,
      $t$Un componente es una directiva con plantilla propia: controla un trozo de la vista. Una directiva sin plantilla añade comportamiento a un elemento que ya existe. Las estructurales (@if, @for, *ngIf) cambian el DOM; las de atributo (ngClass, ngStyle) cambian apariencia o comportamiento.$t$,
      $t$La frase que buscan: todo componente es una directiva, pero no toda directiva es un componente.$t$,
      ARRAY['angular', 'mid-junior', 'componentes']),

     ($t$¿Qué tipos de data binding existen?$t$,
      $t$Cuatro. Interpolación {{ valor }} y binding de propiedad [prop] van de la clase a la plantilla; el de evento (click) va de la plantilla a la clase; y [(ngModel)] es bidireccional, azúcar sintáctico de [ngModel] + (ngModelChange).$t$,
      $t$Si preguntan por el "banana in a box" [( )] se refieren al binding bidireccional.$t$,
      ARRAY['angular', 'mid-junior', 'componentes']),

     ($t$¿Cómo se declara una entrada (input) de un componente?$t$,
      $t$Clásico: @Input() titulo: string. Desde Angular 17.1 existe la API de señales: titulo = input<string>() o input.required<string>(), que devuelve una señal de solo lectura y se lee llamándola, titulo().$t$,
      $t$Con input.required el compilador obliga al padre a pasarlo; con @Input había que confiar en que llegara.$t$,
      ARRAY['angular', 'mid-junior', 'componentes']),

     ($t$¿Cómo comunica un componente hijo con su padre?$t$,
      $t$Con una salida: @Output() guardado = new EventEmitter<Card>(), o la API nueva guardado = output<Card>(). El hijo llama a guardado.emit(valor) y el padre escucha con (guardado)="onGuardado($event)".$t$,
      $t$Si los componentes no son padre e hijo directos, la respuesta correcta es un servicio compartido, no encadenar outputs por media aplicación.$t$,
      ARRAY['angular', 'mid-junior', 'componentes']),

     ($t$¿Qué es la proyección de contenido?$t$,
      $t$Insertar dentro de un componente el contenido que escribe quien lo usa, con <ng-content>. Es lo que permite componentes contenedores reutilizables: una tarjeta, un modal, un panel.$t$,
      $t$Con el atributo select en ng-content se colocan trozos distintos en sitios distintos de la plantilla.$t$,
      ARRAY['angular', 'mid-junior', 'componentes']),

     ($t$¿Para qué sirve ViewChild?$t$,
      $t$Para acceder desde la clase a un elemento o componente de su propia plantilla. La forma recomendada hoy es la señal viewChild(). El valor no existe hasta ngAfterViewInit.$t$,
      $t$Si solo quieres cambiar clases o estilos, casi siempre es mejor un binding que tocar el DOM a mano.$t$,
      ARRAY['angular', 'mid-junior', 'componentes']),

     ($t$¿Qué es ViewEncapsulation?$t$,
      $t$Cómo aísla Angular los estilos de un componente. Por defecto (Emulated) añade un atributo único a los elementos, de modo que el CSS del componente no se escapa. None desactiva el aislamiento y ShadowDom usa el shadow DOM del navegador.$t$,
      $t$Es la razón de que los estilos globales sí lleguen al componente, pero los del componente no salgan de él.$t$,
      ARRAY['angular', 'mid-junior', 'componentes']),

     -- ── Sintaxis de plantilla moderna ───────────────────────────────────
     ($t$¿Qué diferencia hay entre *ngIf y @if?$t$,
      $t$Hacen lo mismo, pero @if es el bloque de control de flujo integrado desde Angular 17: no hay que importar CommonModule, tiene @else if y @else, y el compilador genera mejor código. *ngIf es la directiva estructural de siempre.$t$,
      $t$El equivalente del "as" es @if (expresion; as valor) { ... }.$t$,
      ARRAY['angular', 'mid-junior', 'plantillas']),

     ($t$¿Para qué sirve track en @for?$t$,
      $t$Para que Angular identifique cada elemento de la lista y reutilice su nodo del DOM en vez de recrearlo cuando la colección cambia. Sin él, un cambio pequeño repinta toda la lista y se pierde estado como el foco o el scroll.$t$,
      $t$En @for track es obligatorio. En *ngFor era opcional (trackBy) y por eso mucha gente nunca lo usó.$t$,
      ARRAY['angular', 'mid-junior', 'plantillas', 'rendimiento']),

     ($t$¿Qué es un pipe y qué diferencia hay entre puro e impuro?$t$,
      $t$Una transformación de un valor en la plantilla: {{ fecha | date }}. Un pipe puro solo se recalcula si cambia la referencia de su entrada; uno impuro se ejecuta en cada ciclo de detección de cambios.$t$,
      $t$Los impuros son caros y hay que justificarlos. async es impuro por naturaleza, porque el valor llega con el tiempo.$t$,
      ARRAY['angular', 'mid-junior', 'plantillas']),

     -- ── Inyección de dependencias ───────────────────────────────────────
     ($t$¿Qué es la inyección de dependencias en Angular?$t$,
      $t$Un patrón en el que una clase no crea sus dependencias, sino que las pide y Angular se las entrega. Se piden en el constructor o con la función inject(). Permite sustituir implementaciones sin tocar al consumidor, que es lo que hace testeable el código.$t$,
      $t$inject() solo funciona en contexto de inyección: inicializadores de campo, constructor o factories. Llamarlo dentro de un método falla.$t$,
      ARRAY['angular', 'mid-junior', 'di']),

     ($t$¿Qué significa providedIn: 'root' en un servicio?$t$,
      $t$Que el servicio se registra en el inyector raíz: hay una sola instancia para toda la aplicación (singleton) y además es tree-shakable, es decir, si nadie lo inyecta no entra en el bundle.$t$,
      $t$Alternativas: providers en un componente, que da una instancia por instancia de ese componente; o providers en una ruta, para acotarlo a una zona.$t$,
      ARRAY['angular', 'mid-junior', 'di']),

     ($t$¿Qué es un componente standalone?$t$,
      $t$Un componente que declara sus propias dependencias en imports y no necesita estar en el declarations de un NgModule. Desde Angular 19 es el modo por defecto.$t$,
      $t$Con standalone se arranca con bootstrapApplication() y los providers globales van en app.config.ts, no en AppModule.$t$,
      ARRAY['angular', 'mid-junior', 'di']),

     -- ── Ciclo de vida ───────────────────────────────────────────────────
     ($t$Nombra los lifecycle hooks que más se usan.$t$,
      $t$ngOnInit, tras recibir las primeras entradas; ngOnChanges, cada vez que cambia una entrada; ngOnDestroy, al destruir el componente, donde se limpia; y ngAfterViewInit, cuando la vista y los ViewChild ya existen.$t$,
      $t$El orden importa y lo preguntan: ngOnChanges se ejecuta ANTES que ngOnInit.$t$,
      ARRAY['angular', 'mid-junior', 'ciclo-de-vida']),

     ($t$¿Constructor o ngOnInit? ¿Qué va en cada uno?$t$,
      $t$El constructor es de JavaScript, no de Angular: solo para inyectar dependencias y asignar. Ahí las entradas todavía no tienen valor. ngOnInit se ejecuta cuando Angular ya las ha establecido, así que ahí va la carga inicial de datos y la lógica de arranque.$t$,
      $t$Pregunta de seguimiento clásica: ¿por qué no llamar a la API en el constructor? Porque las entradas aún no están y porque complica el test.$t$,
      ARRAY['angular', 'mid-junior', 'ciclo-de-vida']),

     -- ── RxJS ────────────────────────────────────────────────────────────
     ($t$¿Qué es un Observable y en qué se diferencia de una Promesa?$t$,
      $t$Un flujo de valores en el tiempo. Tres diferencias: puede emitir muchos valores y la promesa solo uno; es perezoso, no ocurre nada hasta que alguien se suscribe; y es cancelable. Además trae operadores para transformar el flujo.$t$,
      $t$HttpClient devuelve Observables aunque solo emitan un valor, precisamente por la cancelación y los operadores.$t$,
      ARRAY['angular', 'mid-junior', 'rxjs']),

     ($t$¿Qué hace el pipe async?$t$,
      $t$Se suscribe al Observable desde la plantilla, muestra el último valor emitido y se da de baja solo cuando el componente se destruye.$t$,
      $t$Es la forma de evitar el error más común con RxJS: suscribirse a mano y olvidar el unsubscribe.$t$,
      ARRAY['angular', 'mid-junior', 'rxjs']),

     ($t$¿Cómo evitas fugas de memoria con las suscripciones?$t$,
      $t$Con el pipe async, con takeUntilDestroyed(), o guardando la suscripción y llamando a unsubscribe() en ngOnDestroy.$t$,
      $t$Matiz que suma puntos: las peticiones de HttpClient se completan solas al emitir, así que el riesgo real está en los flujos infinitos, como valueChanges de un formulario, un interval o eventos del router.$t$,
      ARRAY['angular', 'mid-junior', 'rxjs']),

     ($t$Cita los operadores de RxJS que más se usan y qué hace cada uno.$t$,
      $t$map transforma cada valor; filter descarta los que no cumplen una condición; tap ejecuta un efecto sin alterar el valor; switchMap encadena con otro Observable; catchError captura el error y devuelve un flujo alternativo.$t$,
      $t$tap es el operador de depuración: permite meter un console.log en medio sin cambiar nada del flujo.$t$,
      ARRAY['angular', 'mid-junior', 'rxjs']),

     ($t$¿Qué diferencia hay entre switchMap, mergeMap y concatMap?$t$,
      $t$Los tres encadenan un Observable con otro. switchMap cancela el anterior cuando llega un valor nuevo; mergeMap los lanza todos en paralelo sin garantizar el orden; concatMap los encola y respeta el orden de llegada.$t$,
      $t$El ejemplo que esperan: un buscador donde el usuario teclea pide switchMap, porque solo interesa la última búsqueda.$t$,
      ARRAY['angular', 'mid-junior', 'rxjs']),

     ($t$¿Qué es un interceptor HTTP?$t$,
      $t$Una función que se sitúa entre HttpClient y la red y ve pasar todas las peticiones y sus respuestas. Sirve para añadir la cabecera de autenticación, registrar errores, reintentar o mostrar un indicador de carga global.$t$,
      $t$Hoy se registran como funciones: provideHttpClient(withInterceptors([miInterceptor])).$t$,
      ARRAY['angular', 'mid-junior', 'rxjs', 'http']),

     -- ── Detección de cambios y señales ──────────────────────────────────
     ($t$¿Qué es la detección de cambios y qué hace OnPush?$t$,
      $t$Es el proceso por el que Angular comprueba si el modelo cambió para actualizar la vista. Por defecto recorre todo el árbol de componentes ante cualquier evento. Con ChangeDetectionStrategy.OnPush un componente solo se revisa si cambia la referencia de una de sus entradas, si se dispara un evento dentro de él o si cambia una señal que lee.$t$,
      $t$De ahí que con OnPush haya que tratar los objetos como inmutables: mutar una propiedad no cambia la referencia y la vista no se entera.$t$,
      ARRAY['angular', 'mid-junior', 'rendimiento']),

     ($t$¿Qué son las señales (signals)?$t$,
      $t$Un contenedor de un valor que avisa a quien lo lee cuando cambia. Se lee llamándolo: contador(). Permiten a Angular saber exactamente qué vistas dependen de qué dato, en vez de recorrer todo el árbol comprobando.$t$,
      $t$Existen desde Angular 16 y son la base del futuro modo sin Zone.js.$t$,
      ARRAY['angular', 'mid-junior', 'señales']),

     ($t$¿Qué diferencia hay entre signal, computed y effect?$t$,
      $t$signal() guarda un valor, que se cambia con set() o update(). computed() deriva un valor de otras señales y se recalcula solo cuando alguna cambia y alguien lo lee. effect() ejecuta un efecto secundario cada vez que cambia alguna de las señales que lee.$t$,
      $t$Regla práctica: si el valor se puede derivar, computed. effect es para lo que sale de Angular: escribir en localStorage, registrar un log, tocar el título de la página.$t$,
      ARRAY['angular', 'mid-junior', 'señales']),

     -- ── Formularios ─────────────────────────────────────────────────────
     ($t$Formularios template-driven o reactivos: ¿cuál eliges y por qué?$t$,
      $t$Los template-driven se definen en la plantilla con ngModel y van bien para un caso muy simple. Los reactivos se definen en la clase con FormGroup y FormControl: el estado y la validación viven en TypeScript, se testean sin renderizar y escalan mejor.$t$,
      $t$En una entrevista, responde reactivos en cuanto haya validación, campos dependientes o lógica condicional. Es lo que se usa en producción.$t$,
      ARRAY['angular', 'mid-junior', 'formularios']),

     ($t$¿Cómo se valida un campo en un formulario reactivo?$t$,
      $t$Pasando validadores al control: nombre: ['', [Validators.required, Validators.maxLength(120)]]. En la plantilla se consulta control.invalid junto con control.touched o control.dirty, para no enseñar el error antes de que el usuario haya escrito nada.$t$,
      $t$Un validador propio es una función que recibe el control y devuelve null si es válido, o un objeto de error como { minEdad: true }.$t$,
      ARRAY['angular', 'mid-junior', 'formularios']),

     -- ── Router ──────────────────────────────────────────────────────────
     ($t$¿Cómo se leen los parámetros de una ruta?$t$,
      $t$Con ActivatedRoute: route.snapshot.paramMap.get('id') si la pantalla no se reutiliza, o suscribiéndose a route.paramMap si el mismo componente puede recibir otro id sin destruirse. Con withComponentInputBinding() llegan directamente como entradas del componente.$t$,
      $t$La trampa favorita: usar snapshot y navegar de /decks/1 a /decks/2. El componente no se recrea y el id se queda con el valor viejo.$t$,
      ARRAY['angular', 'mid-junior', 'router']),

     ($t$¿Qué es la carga perezosa y cómo se hace hoy?$t$,
      $t$Cargar el código de una pantalla solo cuando se navega a ella, para que el bundle inicial sea pequeño. Con componentes standalone: loadComponent: () => import('./x.component').then(m => m.XComponent).$t$,
      $t$Con módulos era loadChildren. Se comprueba en el build: cada ruta perezosa aparece como un chunk aparte en la salida.$t$,
      ARRAY['angular', 'mid-junior', 'router', 'rendimiento']),

     ($t$¿Qué es un guard y para qué se usa?$t$,
      $t$Una función que decide si se permite una navegación. canActivate protege la entrada a una ruta, típicamente comprobando sesión o permisos; canDeactivate impide salir, por ejemplo si hay cambios sin guardar. Devuelve un boolean, un UrlTree para redirigir, o un Observable de eso.$t$,
      $t$Desde Angular 15 son funciones, no clases: las dependencias se piden con inject() dentro de la propia función.$t$,
      ARRAY['angular', 'mid-junior', 'router']),

     -- ── Build ───────────────────────────────────────────────────────────
     ($t$¿Qué diferencia hay entre AOT y JIT?$t$,
      $t$AOT compila las plantillas durante el build, así que el navegador recibe código ya compilado: arranca antes, el bundle es menor y los errores de plantilla se detectan al compilar. JIT compilaba en el propio navegador al arrancar. Desde Angular 9, AOT es el modo por defecto.$t$,
      $t$Si algo falla al hacer build y no en desarrollo, suele ser AOT siendo más estricto con los tipos de la plantilla.$t$,
      ARRAY['angular', 'mid-junior', 'build'])

     ) AS c(front, back, notes, tags)
WHERE NOT EXISTS (
    SELECT 1 FROM cards WHERE cards.deck_id = d.id AND cards.front = c.front
);

COMMIT;

-- Comprobación:
--   SELECT count(*) FROM cards c JOIN decks d ON d.id = c.deck_id
--   WHERE d.name = 'Angular (entrevista mid-junior)';   -- debe dar 30
