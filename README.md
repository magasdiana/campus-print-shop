# Print shop on campus

Система замовлення друку для кампусної друкарні дозволяє студентам та викладачам подавати замовлення на друк файлів із заданими параметрами, а операторам — обробляти чергу та готувати замовлення до видачі. Сьогодні замовлення часто передають через пошту, месенджери або флешки на місці й ведуть облік у таблицях чи нотатках. Через це файли губляться або друкуються з неправильними налаштуваннями, перед дедлайнами виникає плутанина в черзі, а клієнти не знають, чи готове замовлення і чи пройшла оплата.

| | |
|---|---|
| **Author** | Магас Діана, ІПЗ-32 |
| **Roles** | Customer, Operator |
| **Main use case** | UC1 Place Print Order |
| **Entity with a life cycle** | PrintOrder: Submitted → Paid → Printing → Ready → Collected, or Cancelled |
| **External system** | Payment Provider |

## Labs

| Lab | What is in it | Page |
|---|---|---|
| 1 — Requirements | use case diagram; the specification of one use case | [docs/1-requirements](docs/1-requirements/README.md) |
| 2 — Structure and data | class diagram; ERD; how one maps to the other | [docs/2-structure](docs/2-structure/README.md) |
| 3 — Behavior | one sequence diagram; one state machine with its state-event table | [docs/3-behavior](docs/3-behavior/README.md) |
| 4 — Architecture | C4 model: system context and container views; one decision record | [docs/4-architecture](docs/4-architecture/README.md) |
| 5 — Build and check | the code of the main use case, and the code compared with the models | [docs/5-build](docs/5-build/README.md) |

How AI was used: [docs/ai-log.md](docs/ai-log.md).

## Business rules

The rules of your subject area that the system must keep, whoever uses it. Write two in Lab 1; add a row whenever
you find another one (a guard or a time event of your state machine in Lab 3 is a business rule too).

| # | Rule |
|---|---|
| BR-1  | Замовлення на друк (`PrintOrder`) містить принаймні одну позицію друку: файл, кількість копій і параметри друку (формат паперу, кольоровість, одно/ двосторонній друк). |
| BR-2 | Замовлення переходить до стану `Printing` лише після підтвердження оплати від Payment Provider. Скасоване замовлення (`Cancelled`) друкувати не можна. |
| BR-3 | Неоплачене замовлення (`Submitted`) скасовується автоматично через 15 хвилин. |
| BR-4 | Друк починається лише тоді, коли в наявності достатньо паперу потрібного формату. |
