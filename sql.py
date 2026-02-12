import sqlite3

def initialize_database():
    connection = sqlite3.connect("student.db")
    cursor = connection.cursor()

    # SAFER TABLE STRUCTURE
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS STUDENT(
        ID INTEGER PRIMARY KEY AUTOINCREMENT,
        NAME TEXT NOT NULL,
        CLASS TEXT NOT NULL,
        SECTION TEXT NOT NULL,
        MARKS INTEGER NOT NULL,
        PHONE TEXT UNIQUE
    );
    """)

    # Only insert data if table empty
    cursor.execute("SELECT COUNT(*) FROM STUDENT")
    count = cursor.fetchone()[0]

    if count == 0:
        students = [
            ('Tatenda Andre','Cyber Security','A',100,'+263771000001'),
            ('Panashe Trey','Cyber Security','A',90,'+263771000002'),
            ('Sharon Rose','Cyber Security','A',86,'+263771000003'),
            ('Mandla','Data Science','C',50,'+263771000004'),
            ('Camelyta','Data Science','D',35,'+263771000005'),
            ('Tadiwa','Programming','B',85,'+263771000006'),
            ('Hakeem','Programming','B',75,'+263771000007'),
        ]

        cursor.executemany("""
        INSERT INTO STUDENT (NAME, CLASS, SECTION, MARKS, PHONE)
        VALUES (?,?,?,?,?)
        """, students)

        print("Database initialized and sample data inserted.")
    else:
        print("Database already contains data.")

    connection.commit()

    print("\nCurrent records:\n")
    for row in cursor.execute("SELECT * FROM STUDENT"):
        print(row)

    connection.close()


if __name__ == "__main__":
    initialize_database()
