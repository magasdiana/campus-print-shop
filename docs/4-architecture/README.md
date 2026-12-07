# Lab 4 — Architecture

The model is one text file: [workspace.dsl](workspace.dsl) (Structurizr DSL). Both pictures below are **views of that
one model**, exported from it.

## System context view

![System context view](context.svg)

## Container view

![Container view](containers.svg)

| Container | Technology | What it is responsible for |
|---|---|---|
| **Web App** | HTML, JavaScript | сторінки, на яких Customer оформлює замовлення, а Operator працює з чергою; жодних бізнес-правил |
| **API** | Python | усі бізнес-правила: перевірка замовлення, життєвий цикл `PrintOrder`, розмова з Payment Provider |
| **Database** | SQLite | усе, що система має пам'ятати: замовлення, позиції друку, формати паперу, оплати, людей |

## ADR-001 — The order is stored before the payment is requested

**Status:** accepted

**Context.** У UC1 Place Print Order система має отримати оплату від Payment Provider (кроки 6–7). Це зовнішня система: вона може відхилити оплату (extension 7a) або не відповісти (7b). Use case вимагає, щоб у цих випадках замовлення лишилося зі статусом `Submitted`, а Customer міг повторити оплату. Payment Provider може також відповісти із запізненням, коли замовлення вже скасувалося за таймером (знахідка F1 у Лабі 3).

**Decision.** API спочатку записує `PrintOrder` зі статусом `Submitted` разом з його позиціями друку в одній транзакції (крок 5) і лише потім просить оплату в Payment Provider (крок 6). Після підтвердження API в одній транзакції ставить статус `Paid` і записує `Payment`.

**Consequences.**

- ✓ Замовлення не губиться, навіть якщо Payment Provider не працює або відхиляє оплату: Customer його бачить і може повторити оплату.
- ✓ Запізнілу оплату можна зіставити із замовленням, бо воно вже є в базі (F1).
- ✗ Накопичуються неоплачені замовлення `Submitted`; їх треба скасовувати за таймером (BR-3), тобто ще одна задача в API.
- ✗ Два окремі записи (створення, потім оплата): якщо API зупиниться між ними, гроші списані, а статус лишився `Submitted`; такі випадки треба звіряти з Payment Provider.
- ✗ Підтвердження після скасування треба повертати грошима (перехід `Cancelled → Cancelled` з `refund` у Лабі 3).

**Alternatives that were rejected.** Просити оплату першою, а замовлення зберігати лише після успіху: простіше й без неоплачених замовлень, але якщо запис у базу не вдасться після списання грошей, Customer заплатить за замовлення, якого немає, а при відсутності відповіді (7b) не лишається сліду, до якого можна прив'язати запізнілу оплату. Оплата на сторінці провайдера з вебхуком про результат: надійніше, але потрібні додатковий ендпоінт і перевірка підпису, для одного кампусу це зайве.
