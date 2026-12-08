# robot_api_real.py (ЗАГЛУШКА)
# Этот файл полностью имитирует работу робота, позволяя интерфейсу запускаться.
# Все методы возвращают True/False или пустые списки, но не падают.

class RobotARM165:
    def __init__(self):
        self.connected = False
        self.gripper_closed = False
        self.conveyor_on = False
        self.robot = None  # Имитация внутреннего объекта
        self.current_pose = [0.0, 0.0, 0.0]

    # --- Подключение ---
    def connect(self):
        self.connected = True
        return True

    def disconnect(self):
        self.connected = False
        return True

    def disengage(self):
        self.connected = False
        return True

    def engage(self):
        return True

    # --- Управление движением (Модуль А) ---
    def move_to_start(self):
        return True

    def activateMoveToStart(self):
        return True

    def toggle_gripper(self, state):
        self.gripper_closed = state
        return True

    def toolON(self):
        self.gripper_closed = True
        return True

    def toolOFF(self):
        self.gripper_closed = False
        return True

    def toggle_conveyor(self, state):
        self.conveyor_on = state
        return True

    def conveyer_start(self):
        self.conveyor_on = True
        return True

    def conveyer_stop(self):
        self.conveyor_on = False
        return True

    def pause(self):
        return True

    def stop(self):
        return True

    def reset(self):
        return True

    def play(self):
        return True

    def manualJointMode(self):
        return True

    def manualCartMode(self):
        return True

    def setJointVelocity(self, velocities):
        # Просто запоминаем, что пришел список
        self.current_pose = velocities
        return True

    def setCartesianVelocity(self, velocities):
        self.current_pose = velocities
        return True

    def setLinearTrackVelocity(self, velocity):
        return True

    def addLinearTrackMove(self, position):
        return True

    # --- Добавление команд в программу (Модуль Б и Г) ---
    def addMoveToPointL(self, waypoints, **kwargs):
        return True

    def addMoveToPointJ(self, waypoints, **kwargs):
        return True

    def addWait(self, wait_time):
        return True

    def addToolState(self, value):
        return True

    def addConveyerState(self, value):
        return True

    # --- Телеметрия (обновление таблиц) ---
    def getMotorPositionTick(self):
        return [0, 0, 0, 0, 0, 0]

    def getMotorPositionRadians(self):
        return [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]

    def getActualTemperature(self):
        return [25.0, 25.0, 25.0, 25.0, 25.0, 25.0]

    def getToolPosition(self):
        return [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]

    def getToolState(self):
        return 1 if self.gripper_closed else 0

    def getActualStateOut(self):
        # Имитируем, что программа всегда выполнена (200)
        return 200

    def getRobotMode(self):
        # Имитируем, что робот в режиме паузы (1)
        return 1

    # --- Дополнительные методы из API (чтобы не было ошибок) ---
    def getRobotState(self):
        return 4 # ENGAGED_S (или любой другой)

    def getManipulability(self):
        return 1.0

    def getLinearTrackPosition(self):
        return [0.0]