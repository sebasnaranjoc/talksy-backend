-- =============================================================================
--  Talksy — mazo "Entrevista de trabajo (B1)"
-- =============================================================================
--  Contenido opcional, no infraestructura: a diferencia de 00/01/02, este
--  script no hace falta para que la aplicación funcione. Es un mazo de ejemplo
--  listo para estudiar.
--
--      psql -U talksy -d talksy -f sql/03_deck_entrevista_b1.sql
--
--  O desde pgAdmin: Query Tool sobre la base `talksy` (conectado como el rol
--  `talksy`, no como `postgres`) → Abrir archivo → F5.
--
--  Idempotente: se puede relanzar. El mazo se busca por (usuario, nombre) y
--  cada tarjeta por (mazo, anverso), así que no se duplica nada. Si editas una
--  tarjeta en la app y vuelves a lanzar el script, tu versión se respeta.
--
--  Anverso  = la pregunta tal cual la hace el entrevistador.
--  Reverso  = respuesta modelo en inglés B1 (frases cortas, conectores simples).
--  Notas    = la estructura o el vocabulario que conviene recordar.
-- =============================================================================

BEGIN;

-- El usuario del modo single-user. Cámbialo si usas otro DEFAULT_USER_EMAIL.
INSERT INTO decks (user_id, name, description, color)
SELECT users.id,
       'Entrevista de trabajo (B1)',
       'Preguntas personales frecuentes en entrevistas de reclutamiento, con respuestas modelo en inglés B1.',
       '#8b5cf6'
FROM users
WHERE users.email = 'demo@talksy.dev'
ON CONFLICT (user_id, name) DO NOTHING;

WITH d AS (
    SELECT decks.id
    FROM decks JOIN users ON users.id = decks.user_id
    WHERE users.email = 'demo@talksy.dev'
      AND decks.name = 'Entrevista de trabajo (B1)'
)
INSERT INTO cards (deck_id, front, back, notes, tags)
SELECT d.id, c.front, c.back, c.notes, c.tags
FROM d,
     (VALUES

     -- ── Presentación ────────────────────────────────────────────────────
     ('Tell me about yourself.',
      'I am a software developer with three years of experience. I studied computer science and I really enjoy building web applications. In my free time I like running and learning new tools.',
      'Tres pasos: qué haces ahora → tu formación o experiencia → un interés personal. Dos o tres frases, no tu biografía.',
      ARRAY['entrevista', 'b1', 'presentación']),

     ('What did you study, and why?',
      'I studied computer science because I was interested in how programs work. I especially enjoyed the subjects about databases and web development.',
      'Pasado simple + "because". Añade qué parte te gustó más: da naturalidad y abre tema de conversación.',
      ARRAY['entrevista', 'b1', 'presentación']),

     ('Tell me about your work experience.',
      'I have worked as a developer for three years. In my first job I worked on small websites, and in my current job I work on a larger product with a team of six people.',
      'Presente perfecto ("I have worked for...") para el total; pasado simple para los trabajos ya terminados.',
      ARRAY['entrevista', 'b1', 'experiencia']),

     ('How would your colleagues describe you?',
      'I think they would describe me as reliable and calm. They often ask me for help when something is not clear.',
      '"They would describe me as + adjetivo". Añade siempre una prueba pequeña, no solo el adjetivo.',
      ARRAY['entrevista', 'b1', 'presentación']),

     -- ── Fortalezas y debilidades ────────────────────────────────────────
     ('What are your main strengths?',
      'I think my main strengths are that I am organised and I learn quickly. For example, in my last job I learned a new tool in two weeks and then I taught it to my team.',
      'Una fortaleza + un ejemplo real. "For example" es el conector que convierte una afirmación vacía en algo creíble.',
      ARRAY['entrevista', 'b1', 'fortalezas']),

     ('What is your biggest weakness?',
      'Sometimes I spend too much time on small details. I am working on this: now I set a time limit for each task and I ask for feedback earlier.',
      'Debilidad real + qué estás haciendo para corregirla. El presente continuo ("I am working on this") suena honesto y en marcha.',
      ARRAY['entrevista', 'b1', 'debilidades']),

     ('Why should we hire you?',
      'Because I have the experience you need and I learn fast. I have done similar work before, so I can be useful from the first weeks.',
      'Conecta tu perfil con la oferta. "so" introduce el beneficio para ellos, que es lo que quieren oír.',
      ARRAY['entrevista', 'b1', 'fortalezas']),

     ('What motivates you?',
      'I feel motivated when I solve real problems and when I see that my work is useful for other people. Learning something new also motivates me a lot.',
      '"I feel motivated when...". Evita responder que el dinero: es cierto, pero no es la respuesta que buscan.',
      ARRAY['entrevista', 'b1', 'motivación']),

     -- ── La empresa y el puesto ──────────────────────────────────────────
     ('Why do you want to work here?',
      'I want to work here because I like the products your company makes. I have read about your team and I think I can learn a lot. I also share your focus on quality.',
      'Habla de la empresa, no de ti. Necesitas una razón concreta que solo se sepa si has investigado.',
      ARRAY['entrevista', 'b1', 'empresa']),

     ('What do you know about our company?',
      'I know that you started ten years ago and that you work mainly with clients in Europe. I read on your website that you have just launched a new product.',
      'Un dato concreto y algo reciente. "I read on your website that..." demuestra que has hecho el trabajo previo.',
      ARRAY['entrevista', 'b1', 'empresa']),

     ('What are you looking for in your next job?',
      'I am looking for a job where I can grow and work with a good team. I would also like to have more contact with the users of the product.',
      '"I am looking for a job where I can + verbo". Es la estructura más útil de toda la entrevista.',
      ARRAY['entrevista', 'b1', 'empresa']),

     ('Do you have any questions for us?',
      'Yes, thank you. What does a normal week look like in this role? And how do you measure success in the first six months?',
      'Di siempre que sí. Lleva dos preguntas preparadas: quedarse callado aquí resta mucho.',
      ARRAY['entrevista', 'b1', 'empresa']),

     -- ── Situaciones y competencias ──────────────────────────────────────
     ('Tell me about a difficult situation at work.',
      'Last year we had a problem with a deadline because a colleague was ill. I talked to my manager, we changed the priorities and I worked with another team. In the end we delivered on time.',
      'Método STAR: situación → tarea → acción → resultado. Termina SIEMPRE con el resultado, aunque sea breve.',
      ARRAY['entrevista', 'b1', 'competencias']),

     ('Tell me about a mistake you made.',
      'Once I sent a report with the wrong data. I told my manager immediately, I corrected it the same day, and after that I started checking my work with a checklist.',
      'Error → reacción rápida → qué cambiaste después. Lo que se valora es el aprendizaje, no el error.',
      ARRAY['entrevista', 'b1', 'competencias']),

     ('Tell me about a time you worked with a difficult person.',
      'I once worked with someone who did not answer my messages. I asked for a short meeting, we agreed how to communicate, and after that it was much easier.',
      'Sin juicios personales sobre nadie. Céntrate en lo que hiciste tú para resolverlo.',
      ARRAY['entrevista', 'b1', 'competencias']),

     ('How do you deal with stress?',
      'When I am under pressure, I make a list and I start with the most important task. I also take short breaks, because that helps me concentrate.',
      '"to be under pressure" y "to deal with" son dos expresiones que aparecen en casi toda entrevista.',
      ARRAY['entrevista', 'b1', 'competencias']),

     ('How do you organise your time?',
      'I plan my week on Monday and I write down my tasks. I do the most difficult things in the morning, because that is when I concentrate better.',
      '"to plan", "to write down", "to set priorities". Menciona un método concreto, no una intención.',
      ARRAY['entrevista', 'b1', 'competencias']),

     ('Do you prefer working in a team or on your own?',
      'I am happy with both. I enjoy working in a team because we share ideas, but I can also work on my own when I need to concentrate.',
      '"both" es la respuesta segura, pero hay que justificar cada opción con una razón corta o suena a evasiva.',
      ARRAY['entrevista', 'b1', 'competencias']),

     ('How do you keep learning?',
      'I take online courses and I read technical blogs. I also try new things in small personal projects, because I learn better by practising.',
      '"by + -ing" para explicar el método: "I learn by practising", "I improve by reading".',
      ARRAY['entrevista', 'b1', 'competencias']),

     -- ── Futuro y condiciones ────────────────────────────────────────────
     ('Where do you see yourself in five years?',
      'In five years I would like to be a senior developer and maybe lead a small team. I want to keep learning and take more responsibility.',
      '"I would like to" suena mejor que "I want" para planes lejanos: es menos rotundo y más educado.',
      ARRAY['entrevista', 'b1', 'futuro']),

     ('Why are you leaving your current job?',
      'I am looking for a new challenge. I have learned a lot in my current job, but now I would like to work on bigger projects.',
      'Nunca hables mal de tu jefe ni de la empresa anterior. Enfócalo en lo que buscas, no en lo que huyes.',
      ARRAY['entrevista', 'b1', 'futuro']),

     ('What are your salary expectations?',
      'I am flexible. Based on my experience and the market, I am looking for a salary between 30,000 and 35,000 euros a year, but I am open to discussing it.',
      'Cambia la cifra por tu rango real. Da un rango, nunca un número exacto, y cierra con "I am open to discussing it".',
      ARRAY['entrevista', 'b1', 'condiciones']),

     ('Would you be able to travel or relocate?',
      'Yes, I would be able to travel from time to time. I am also open to relocating if the project is interesting.',
      '"to be willing to", "to relocate". Responde con claridad: las condiciones largas aquí suenan a "no".',
      ARRAY['entrevista', 'b1', 'condiciones']),

     ('When can you start?',
      'I need to give notice in my current job, so I could start at the beginning of next month.',
      '"to give notice" = avisar de que te vas. Da una fecha concreta, no "as soon as possible".',
      ARRAY['entrevista', 'b1', 'condiciones'])

     ) AS c(front, back, notes, tags)
WHERE NOT EXISTS (
    SELECT 1 FROM cards WHERE cards.deck_id = d.id AND cards.front = c.front
);

COMMIT;

-- Comprobación:
--   SELECT count(*) FROM cards c JOIN decks d ON d.id = c.deck_id
--   WHERE d.name = 'Entrevista de trabajo (B1)';   -- debe dar 24
