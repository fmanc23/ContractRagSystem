from datetime import datetime

class Log:
    __log_path = None
    __dt_format = None

    @classmethod
    def initLogger(self, log_folder, dt_format):
        now = datetime.now()
        file_name = now.strftime(dt_format)
        self.__log_path = "{0}{1}.log".format(log_folder, file_name)
        self.__dt_format = dt_format
        f = open(self.__log_path, 'x')
        f.close()

    @classmethod
    def update(self, message):
        f = open(self.__log_path, 'a')
        now = datetime.now()
        curr_time = now.strftime(self.__dt_format)
        f.write(curr_time + " -> " + message + "\n")
        f.close()

    @classmethod
    def update_log(self, phrase):
        Log.update(phrase)
        print(phrase)