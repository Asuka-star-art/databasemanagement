import os
import sqlite3


def reset_db(path: str) -> sqlite3.Connection:
    if os.path.exists(path):
        os.remove(path)
    return sqlite3.connect(path)


def create_student_db() -> None:
    conn = reset_db("databases/student.db")
    c = conn.cursor()

    c.execute(
        """CREATE TABLE student
           (id INTEGER PRIMARY KEY, name TEXT, age INTEGER, gender TEXT, major TEXT)"""
    )
    c.execute(
        """CREATE TABLE course
           (id INTEGER PRIMARY KEY, name TEXT, credit INTEGER, teacher TEXT)"""
    )
    c.execute(
        """CREATE TABLE score
           (student_id INTEGER, course_id INTEGER, score INTEGER,
            PRIMARY KEY (student_id, course_id))"""
    )

    students = [
        (1, "张三", 20, "男", "计算机科学"),
        (2, "李四", 21, "女", "计算机科学"),
        (3, "王五", 19, "男", "电子工程"),
        (4, "赵六", 22, "女", "软件工程"),
        (5, "孙七", 20, "男", "电子工程"),
    ]
    courses = [
        (1, "数据库原理", 3, "王老师"),
        (2, "操作系统", 4, "李老师"),
        (3, "计算机网络", 3, "张老师"),
        (4, "高等数学", 4, "刘老师"),
    ]
    scores = [
        (1, 1, 85),
        (1, 2, 90),
        (1, 3, 78),
        (1, 4, 92),
        (2, 1, 92),
        (2, 2, 88),
        (2, 3, 95),
        (2, 4, 87),
        (3, 1, 76),
        (3, 2, 82),
        (3, 3, 79),
        (3, 4, 80),
        (4, 1, 88),
        (4, 2, 91),
        (4, 3, 86),
        (4, 4, 93),
        (5, 1, 79),
        (5, 2, 75),
        (5, 3, 83),
        (5, 4, 78),
    ]

    c.executemany("INSERT INTO student VALUES (?,?,?,?,?)", students)
    c.executemany("INSERT INTO course VALUES (?,?,?,?)", courses)
    c.executemany("INSERT INTO score VALUES (?,?,?)", scores)

    conn.commit()
    conn.close()
    print("student.db 创建完成")


def create_company_db() -> None:
    conn = reset_db("databases/company.db")
    c = conn.cursor()

    c.execute(
        """CREATE TABLE department
           (id INTEGER PRIMARY KEY, name TEXT, location TEXT)"""
    )
    c.execute(
        """CREATE TABLE employee
           (id INTEGER PRIMARY KEY, name TEXT, age INTEGER, salary REAL,
            department_id INTEGER, hire_date TEXT)"""
    )

    departments = [
        (1, "技术部", "北京"),
        (2, "市场部", "上海"),
        (3, "财务部", "北京"),
        (4, "人事部", "深圳"),
    ]
    employees = [
        (1, "张明", 30, 15000, 1, "2020-01-15"),
        (2, "李华", 28, 12000, 1, "2021-03-20"),
        (3, "王芳", 35, 18000, 2, "2019-05-10"),
        (4, "赵强", 32, 16000, 2, "2020-08-05"),
        (5, "刘静", 29, 14000, 3, "2021-01-20"),
        (6, "陈伟", 40, 20000, 3, "2018-09-15"),
        (7, "周丽", 27, 11000, 4, "2022-02-10"),
    ]

    c.executemany("INSERT INTO department VALUES (?,?,?)", departments)
    c.executemany("INSERT INTO employee VALUES (?,?,?,?,?,?)", employees)

    conn.commit()
    conn.close()
    print("company.db 创建完成")


def create_flight_db() -> None:
    conn = reset_db("databases/flight.db")
    c = conn.cursor()

    c.execute(
        """CREATE TABLE airline
           (id INTEGER PRIMARY KEY, name TEXT, country TEXT)"""
    )
    c.execute(
        """CREATE TABLE flight
           (id INTEGER PRIMARY KEY, airline_id INTEGER, flight_number TEXT,
            departure_city TEXT, arrival_city TEXT, departure_time TEXT,
            arrival_time TEXT, price REAL)"""
    )

    airlines = [
        (1, "中国国航", "中国"),
        (2, "东方航空", "中国"),
        (3, "南方航空", "中国"),
        (4, "海南航空", "中国"),
    ]
    flights = [
        (1, 1, "CA1234", "北京", "上海", "08:00", "10:30", 680),
        (2, 1, "CA5678", "北京", "广州", "09:30", "12:45", 850),
        (3, 2, "MU1234", "上海", "北京", "11:00", "13:30", 650),
        (4, 2, "MU5678", "上海", "深圳", "14:00", "16:45", 720),
        (5, 3, "CZ1234", "广州", "北京", "07:30", "10:45", 820),
        (6, 3, "CZ5678", "广州", "上海", "13:00", "15:30", 780),
        (7, 4, "HU1234", "深圳", "上海", "10:00", "12:30", 700),
        (8, 4, "HU5678", "深圳", "北京", "15:00", "18:15", 880),
    ]

    c.executemany("INSERT INTO airline VALUES (?,?,?)", airlines)
    c.executemany("INSERT INTO flight VALUES (?,?,?,?,?,?,?,?)", flights)

    conn.commit()
    conn.close()
    print("flight.db 创建完成")


if __name__ == "__main__":
    os.makedirs("databases", exist_ok=True)
    create_student_db()
    create_company_db()
    create_flight_db()
