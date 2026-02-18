# TGMU Schedule Bot
## Functionality
Бот позваляет регистрироватся от лица студента, преподавателя и админа. От лица студента можно просматривать свое расписание. Преподаватель может назначать кабинет для пар у любой группы у которой преподает. Админ может менять расписание, создавать новые пары.

## Settings
### Config
Пример config.json:
```
[
  {
    "TOKEN_API": "8415369693:AAHxT9zrhi_TrvCZB8Kb5Cf_bLiY_CiN92Q",
    "passwords": {
      "password_teacher": "123",
      "password_admin": "1234",
      "password_testing": "12345"
    }
  }
]
```

## Commands
+ `/start` - Запустить бота
+ `/add` - Добавить пару