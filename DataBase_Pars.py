import aiosqlite
import asyncio
from datetime import date, datetime
import json


class DataBasePars:
    def __init__(self, db_path="database.db"):
        self.db_path = db_path

    async def connect(self):
        conn = await aiosqlite.connect(self.db_path, timeout=30)
        conn.row_factory = aiosqlite.Row
        return conn

    async def create_db(self):
        conn = await self.connect()
        try:
            async with conn.cursor() as cursor:
                create_table_query = """
                CREATE TABLE IF NOT EXISTS pars (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name_par TEXT NOT NULL,
                    date_start TEXT NOT NULL,
                    date_finish TEXT NOT NULL,
                    day_week INTEGER NOT NULL,
                    time TEXT NOT NULL,
                    cabinet TEXT NOT NULL,
                    facultet TEXT NOT NULL,
                    group_name INTEGER NOT NULL
                )
                """
                await cursor.execute(create_table_query)
                await conn.commit()
        finally:
            await conn.close()

    async def add_data(self, name_par: str, date_start: str, date_finish: str, day_week: int, time: str, cabinet: str, facultet: str, group_name: str):
        result_verify = await self.verify_add_data(name_par, date_start, date_finish, day_week, time, cabinet, facultet, group_name)
        if not(result_verify[0]):
            return result_verify
        conn = await self.connect()
        try:
            async with conn.cursor() as cursor:
                print("Para will added!")
                insert_query = """
                INSERT INTO pars (name_par, date_start, date_finish, day_week, time, cabinet, facultet, group_name)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """
                await cursor.execute(insert_query,
                                     (name_par, date_start, date_finish, day_week, time, cabinet, facultet, group_name))
                await conn.commit()
        finally:
            await conn.close()
        return True,

    async def get_data(self):
        conn = await self.connect()
        try:
            async with conn.cursor() as cursor:
                await cursor.execute("SELECT * FROM pars")
                rows = await cursor.fetchall()
                pars = [dict(row) for row in rows]
                return pars
        finally:
            await conn.close()

    async def get_data_id(self, par_id):
        conn = await self.connect()
        try:
            get_data_id_query = "SELECT * FROM pars WHERE id = ?"
            async with conn.cursor() as cursor:
                await cursor.execute(get_data_id_query, (par_id,))
                rows = await cursor.fetchall()
                para = [dict(row) for row in rows]
                return para
        finally:
            await conn.close()

    async def update_cab(self, par_id, cabinet):
        conn = await self.connect()
        try:
            update_query = "UPDATE pars SET cabinet = ? WHERE id = ?"
            async with conn.cursor() as cursor:
                await cursor.execute(update_query, (cabinet, par_id))
                await conn.commit()
        finally:
            await conn.close()

    async def show_week_pars(self, facultet, group_name):
        conn = await self.connect()
        today = datetime.now().date()
        try:
            show_sort_data_query = f"SELECT * FROM pars WHERE LOWER(facultet) = LOWER(?) AND group_name LIKE ?"
            params = [facultet, f"%{group_name}%"]
            async with conn.cursor() as cursor:
                await cursor.execute(show_sort_data_query, params)
                rows = await cursor.fetchall()
                pars = [dict(row) for row in rows]

                for i, para in enumerate(pars):
                    date_start = para["date_start"].split(".")
                    date_start = list(map(int, date_start[::-1]))
                    date_finish = para["date_finish"].split(".")
                    date_finish = list(map(int, date_finish[::-1]))
                    if 0 >= date_start[2] or 31 < date_start[2]:
                        print(date_start)
                        continue
                    if 0 >= date_finish[2] or 31 < date_finish[2]:
                        print(date_finish)
                        continue
                    if 0 >= date_start[1] or 12 < date_start[1]:
                        print(date_start)
                        continue
                    if 0 >= date_finish[1] or 12 < date_finish[1]:
                        print(date_finish)
                        continue
                    print(date_start, date_finish)
                    pars[i]["date_start"] = date(*date_start)
                    pars[i]["date_finish"] = date(*date_finish)

                pars_week = []
                for para in pars:
                    if para["date_start"] <= today <= para["date_finish"]:
                        pars_week.append(para)
                return pars_week
        finally:
            await conn.close()

    async def show_today_pars(self, facultet, group):
        week_pars = await self.show_week_pars(facultet, group)
        week_day = datetime.now().weekday() + 1

        today_pars = []

        for par in week_pars:
            if par["day_week"] == week_day:
                today_pars.append(par)
        return today_pars

    @staticmethod
    async def verify_date(myDate: str) -> tuple:
        maxMouth = 12

        if not isinstance(myDate, str):
            text_err = "date_par be should str!"
            print(text_err)
            return (False, text_err)

        if len(myDate.split(".")) != 3:
            text_err = "Правильный формат даты: XX.XX.XXXX\n"
            print(text_err)
            return (False, text_err)

        if int(myDate.split(".")[1]) > maxMouth or int(myDate.split(".")[1]) <= 0:
            print("max mouth is 12")
            return (False, "Месяц должен быть числом от 1 до 12\n")

        maxDay = 28
        if int(myDate.split(".")[1]) in [1, 3, 5, 7, 8, 10, 12]:
            maxDay = 31
        elif int(myDate.split(".")[1]) in [4, 6, 9, 11]:
            maxDay = 30
        else: pass

        if int(myDate.split(".")[0]) > maxDay or int(myDate.split(".")[0]) <= 0:
            text_err = f"День в этом месяце должен быть числом от 1 до {maxDay}\n."
            print(text_err)
            return (False, text_err)

        for i in myDate.split("."):
            if not(i.isdigit()):
                text_err = "date be should number"
                print(text_err)
                return (False, text_err)
        return True,

    @staticmethod
    async def verify_time(time: str) -> tuple:
        maxCount = 59
        if not isinstance(time, str):
            text_err = "date_par be should str!"
            print(text_err)
            return (False, text_err)

        if time.count("-") != 1:
            text_err = "Правильный формат времени: XX.XX-XX.XX\n"
            print(text_err)
            return (False, text_err)

        if time.count(".") != 2:
            text_err = "Правильный формат времени: XX.XX-XX.XX\n"
            print(text_err)
            return (False, text_err)


        arr_time = time.split("-")[0].split(".") + time.split("-")[1].split(".")
        for i in arr_time:
            if not i.isdigit():
                text_err = "Время должно содержать цифры\n"
                print(text_err)
                return (False, text_err)

            if int(i) < 0 or int(i) > maxCount:
                text_err = "Время должно быть числом от 00 до 59\n"
                print(text_err)
                return (False, text_err)

        start_time = int(time.split("-")[0].split(".")[0])*60 + int(time.split("-")[0].split(".")[1])
        finish_time = int(time.split("-")[1].split(".")[0])*60 + int(time.split("-")[0].split(".")[1])

        if start_time >= finish_time:
            text_err = "Начало пары должно быть раньше ее конца\n"
            print(text_err)
            return (False, text_err)
        return True,



    @staticmethod
    async def verify_add_data(name_par: str, date_start: str, date_finish: str, day_week: int, time: str, cabinet: str, facultet: str, group_name: str):
        def arrayInArray(arr1: list, arr2: list) -> bool:
            for i in arr1:
                if not i in arr2:
                    return False
            return True

        with open("tree_group.json", "r", encoding="utf-8") as file:
            tree_group = file.read()
            tree_group = json.loads(tree_group)


        all_facultets = tuple([facultet_name.lower() for facultet_name, cuors in tree_group.items()])
        all_groups = []
        for facultet_name, cours in tree_group.items():
            for name_cours, group in cours.items():
                all_groups += group
        all_groups = tuple(map(lambda x: x.lower(), all_groups))
        if date_start > date_finish:
            return (False, "Дата начала должна быть раньше даты конца\n")
        result_startDateVerify = await DataBasePars.verify_date(date_start)
        result_finishDateVerify = await DataBasePars.verify_date(date_finish)

        # myDate = date_finish
        # myDate = datetime.strptime(myDate, "%d.%m.%Y").date()
        # if myDate < datetime.now().date():
        #     text_err = f"Дата конца пары должна быть позже сегоднешнего дня или сегодня."
        #     print(text_err)
        #     return (False, text_err)

        if not (result_startDateVerify[0]):
            return result_startDateVerify
        if not (result_finishDateVerify[0]):
            return result_finishDateVerify

        if not str(day_week) in "1234567":
            text_err = "День недели должен быть числом от 1 до 7\n"
            print(text_err)
            return (False, text_err)

        result_timeVerify = await DataBasePars.verify_time(time)
        if not(result_timeVerify[0]):
            return result_timeVerify
        print(facultet.lower(), all_facultets)
        if not facultet.lower() in all_facultets:
            text_err = "Указанный вами факультет не существует\n"
            print(text_err)
            return (False, text_err)

        all_groupInFacult = []
        for cours, group in tree_group[facultet].items():
            for g in group:
                all_groupInFacult.append(g)
        print(all_groupInFacult)

        group_name = group_name.replace(" ", "")
        group_name = group_name.split(",")
        if not arrayInArray(group_name, all_groupInFacult):
            text_err = "Указанная группа не существует\n"
            print(text_err)
            return (False, text_err)

        return True,



async def main():
    db = DataBasePars("database.db")
    await db.create_db()

    await db.add_data("para1", "09.01.2025", "25.11.2025", 1, "8.30-10.10", "None","Facultet_3", "101")



if __name__ == "__main__":
    asyncio.run(main())