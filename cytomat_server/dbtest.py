import mysql.connector


cfg_remote = {
    'database': "contractiondb2",
    'host': "mysql-unigoe.gwdg.de",
    'user' : "labhub",
    'password': "Q50i59Izs",
    'port': 3307
    }

cfg_mariaDb = {
    'database': "smartlab_db",
    'host': "maxscale.mysql.gwdg.de",
    'user' : "labhub",
    'password': "Q50i59Izs",
    'port': 3307
    }


cfg_local = {
    'database': "smartlabdb",
    'host'    : "localhost",
    'user'    : "labhub",
    'password': "pharma20!9",
    'port'    : 3306
    }


cfg_pipe = {
    'database': "smartlabdb",
    'host'    : "mysql-unigoe.gwdg.de",
    'user'    : "labhub",
    'password': "Q50i59Izs",
    'port'    : 3307
    }


def registerPlate():
    try:
        with mysql.connector.connect(**cfg_mariaDb) as conn:
            with conn.cursor() as cur:
                stmt = """select registerPlate(%s,%s)"""
                cur.execute(stmt, ("PID", "test-sw"))
                result = cur.fetchone()
                #print(result)
    except mysql.connector.errors.DatabaseError as e:
        print(e.errno, e.sqlstate, e.msg)


# https://dev.mysql.com/doc/connector-python/en/connector-python-api-mysqlcursor-callproc.html
def unregisterPlate():
    try:
        with mysql.connector.connect(**cfg) as conn:
            with conn.cursor() as cur:
                cur.callproc('unRegisterPlate', ("PID",))
                for result in cur.stored_results():
                    print("--", result.fetchall())

    except mysql.connector.errors.DatabaseError as e:
        print(e.errno, e.sqlstate, e.msg)



def getStorageSlot():
    try:
        with mysql.connector.connect(**cfg) as conn:
            with conn.cursor() as cur:
                stmt = """select getStorageSlot(%s)"""
                cur.execute(stmt, ("PID",))
                result = cur.fetchone()
                print(result)
    except mysql.connector.errors.DatabaseError as e:
        print(e.errno, e.sqlstate, e.msg)



def getPlates():
    try:
        with mysql.connector.connect(**cfg) as conn:
            with conn.cursor() as cur:
                cur.callproc('getPlates', ("cyt01",)) # device id
                for result in cur.stored_results():
                    print("--", result.fetchall())

    except mysql.connector.errors.DatabaseError as e:
        print(e.errno, e.sqlstate, e.msg)
def main():
    registerPlate()
    unregisterPlate()
    getStorageSlot()
    getPlates()
