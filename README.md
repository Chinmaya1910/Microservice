# Product microservices

Two small services that keep each other up to date without sharing a database. Django manages the products. Flask lists them and takes the likes. Whenever something changes on one side, it sends an event through RabbitMQ, and the other side follows.

```mermaid
flowchart LR
    you([You]) -- "add, change, delete" --> django["Django<br>localhost:8000"]
    you -- "list, like" --> flask["Flask<br>localhost:8001"]
    django -- "product events" --> rabbitmq{{RabbitMQ}}
    rabbitmq -- "product events" --> flask
    flask -- "likes" --> rabbitmq
    rabbitmq -- "likes" --> django
    django --- products[("products<br>and like counts")]
    flask --- likes[("product copies<br>and who liked what")]
```

## Start it

You need Docker.

```bash
git clone https://github.com/Chinmaya1910/Microservice.git
cd Microservice
cp .env.example .env
docker compose up --build
```

## Try it

```bash
# add a product in Django
curl localhost:8000/api/products/ -H 'Content-Type: application/json' \
  -d '{"title": "Racket", "image": "racket.png"}'

# Flask knows it already
curl localhost:8001/api/products/

# like it in Flask, then read the count in Django
curl -X POST localhost:8001/api/products/1/like/
curl localhost:8000/api/products/1/
```

Like it again and Flask refuses. There is one demo user, and a user can like a product only once.

| Service | Request | What it does |
| --- | --- | --- |
| Django, in `admin/` | `GET` and `POST /api/products/` | list the products, add one |
| | `GET`, `PUT` and `DELETE /api/products/1/` | read, change or delete one |
| | `GET /api/user/` | picks a user, Flask asks for it with every like |
| Flask, in `main/` | `GET /api/products/` | lists its own copy of the products |
| | `POST /api/products/1/like/` | likes one |

## Test it

With everything running, open a second terminal:

```bash
docker compose exec admin python manage.py test
docker compose exec main python -m unittest
python3 check_flow.py
```

The last one sends a product through both services and checks every step on the way.

## How it stays in step

- An event leaves the queue only after the database has saved it. If a service stops halfway, RabbitMQ sends the event again.
- Events wait in RabbitMQ while a service is down, and they survive a restart of RabbitMQ.
- A new and a changed product take the same path in Flask, so the same product event can arrive twice without harm.
- The database refuses the second like, not the code, so two clicks at the same moment can't slip through.

## What it leaves out

- There is no login. Every like comes from the demo user.
- If RabbitMQ is down at the moment a product is saved, Flask doesn't hear about it until that product changes again. Saving the event in the same database step (an outbox) would close that gap.
- A like event that arrives twice counts twice.
- Both services run on their development servers.

## Where it comes from

I started this in 2023 with freeCodeCamp's [Python microservices course](https://www.freecodecamp.org/news/python-microservices-course/). Since then it has gained a single start command, tests for both services, and events that survive a crash.
