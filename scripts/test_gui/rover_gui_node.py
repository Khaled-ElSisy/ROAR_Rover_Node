import sys
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32MultiArray, Float64MultiArray
from sensor_msgs.msg import Imu

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QGridLayout, QGroupBox, QLabel, QDoubleSpinBox, QPushButton
)
from PyQt5.QtCore import QThread, pyqtSignal, QObject, Qt, QTimer
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy

# ============================================================================
# PyQt Signal Bridge (Inherits QObject)
# ============================================================================
class TelemetrySignals(QObject):
    """Bridge object that holds PyQt signals to pass data across threads safely."""
    encoder_signal = pyqtSignal(dict)
    imu_signal = pyqtSignal(dict)


# ============================================================================
# ROS 2 Worker Thread
# ============================================================================
class RosWorkerThread(QThread):
    """Worker thread running rclpy spin loop to avoid blocking Qt GUI event loop."""
    
    def __init__(self, node: Node):
        super().__init__()
        self.node = node

    def run(self):
        rclpy.spin(self.node)

    def stop(self):
        self.node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
        self.quit()
        self.wait()


# ============================================================================
# High-Level ROS 2 Node Interface
# ============================================================================
class RoverGuiNode(Node):
    """ROS 2 Node handling telemetry subscriptions and command publishing."""

    def __init__(self, signals: TelemetrySignals):
        super().__init__('rover_gui_node')
        self.signals = signals

        # Best-Effort QoS profile for high-frequency low-latency motor commands
        # High-frequency command QoS explicitly matching micro-ROS defaults
        command_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            durability=DurabilityPolicy.VOLATILE,
            history=HistoryPolicy.KEEP_LAST,
            depth=10
        )

        self.cmd_pub = self.create_publisher(
            Float32MultiArray,
            '/Wheel_RadPerSec',
            command_qos
        )

        # 2. Subscribers
        self.encoder_sub = self.create_subscription(
            Float64MultiArray,
            '/wheel_encoder_Rev',
            self._encoder_cb,
            10
        )

        self.imu_sub = self.create_subscription(
            Imu,
            '/imu',
            self._imu_cb,
            10
        )

    def send_wheel_velocities(self, right_cmd: float, left_cmd: float):
        """Publishes [right_velocity, left_velocity] in rad/s to STM32."""
        msg = Float32MultiArray()
        msg.data = [float(right_cmd), float(left_cmd)]
        self.cmd_pub.publish(msg)

    def _encoder_cb(self, msg: Float64MultiArray):
        if len(msg.data) >= 5:
            telemetry = {
                'right_pos': msg.data[0],
                'left_pos': msg.data[1],
                'right_vel': msg.data[2],
                'left_vel': msg.data[3],
                'timestamp': msg.data[4]
            }
            self.signals.encoder_signal.emit(telemetry)

    def _imu_cb(self, msg: Imu):
        telemetry = {
            'qw': msg.orientation.w,
            'qx': msg.orientation.x,
            'qy': msg.orientation.y,
            'qz': msg.orientation.z,
            'gx': msg.angular_velocity.x,
            'gy': msg.angular_velocity.y,
            'gz': msg.angular_velocity.z,
            'ax': msg.linear_acceleration.x,
            'ay': msg.linear_acceleration.y,
            'az': msg.linear_acceleration.z
        }
        self.signals.imu_signal.emit(telemetry)


# ============================================================================
# PyQt5 Main Application Window
# ============================================================================
class RoverDashboard(QMainWindow):
    """Main Control Panel Window."""

    def __init__(self, ros_node: RoverGuiNode, signals: TelemetrySignals):
        super().__init__()
        self.ros_node = ros_node
        self.signals = signals
        self.is_e_stopped = False
        
        # Command targets that will be continuously published
        self.target_right = 0.0
        self.target_left = 0.0
        
        self.init_ui()

        # Connect bridge signals to GUI update methods
        self.signals.encoder_signal.connect(self.update_encoder_display)
        self.signals.imu_signal.connect(self.update_imu_display)

        # Setup 20 Hz (50 ms) continuous publishing timer
        self.pub_timer = QTimer(self)
        self.pub_timer.timeout.connect(self.publish_current_velocities)
        self.pub_timer.start(50)

    def init_ui(self):
        self.setWindowTitle("Rover Mission Control - High-Level Interface")
        self.resize(1000, 650)
        self.setStyleSheet("""
            QMainWindow { background-color: #1e1e2e; }
            QGroupBox { 
                color: #cdd6f4; 
                font-weight: bold; 
                border: 1px solid #45475a; 
                border-radius: 6px; 
                margin-top: 10px; 
                font-size: 14px;
            }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }
            QLabel { color: #cdd6f4; font-size: 13px; }
            QPushButton { 
                background-color: #89b4fa; 
                color: #11111b; 
                border-radius: 4px; 
                font-weight: bold; 
                padding: 8px;
            }
            QPushButton:hover { background-color: #b4befe; }
            QDoubleSpinBox { 
                background-color: #313244; 
                color: #cdd6f4; 
                border: 1px solid #45475a; 
                border-radius: 4px; 
                padding: 4px;
            }
        """)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        left_layout = QVBoxLayout()
        left_layout.addWidget(self._create_velocity_command_box())
        left_layout.addWidget(self._create_differential_drive_box())
        left_layout.addWidget(self._create_estop_box())
        main_layout.addLayout(left_layout, stretch=4)

        right_layout = QVBoxLayout()
        right_layout.addWidget(self._create_encoder_telemetry_box())
        right_layout.addWidget(self._create_imu_telemetry_box())
        main_layout.addLayout(right_layout, stretch=6)

    def _create_velocity_command_box(self) -> QGroupBox:
        box = QGroupBox("Direct Wheel Velocity Commands (rad/s)")
        layout = QGridLayout(box)

        layout.addWidget(QLabel("Right Wheel Target:"), 0, 0)
        self.spin_right_vel = QDoubleSpinBox()
        self.spin_right_vel.setRange(-30.0, 30.0)
        self.spin_right_vel.setSingleStep(0.5)
        layout.addWidget(self.spin_right_vel, 0, 1)

        layout.addWidget(QLabel("Left Wheel Target:"), 1, 0)
        self.spin_left_vel = QDoubleSpinBox()
        self.spin_left_vel.setRange(-30.0, 30.0)
        self.spin_left_vel.setSingleStep(0.5)
        layout.addWidget(self.spin_left_vel, 1, 1)

        self.btn_send_vel = QPushButton("Publish Velocities")
        self.btn_send_vel.clicked.connect(self.on_send_direct_velocities)
        layout.addWidget(self.btn_send_vel, 2, 0, 1, 2)

        return box

    def _create_differential_drive_box(self) -> QGroupBox:
        box = QGroupBox("Rover Differential Drive Controls")
        layout = QGridLayout(box)

        layout.addWidget(QLabel("Linear Speed (m/s):"), 0, 0)
        self.spin_linear = QDoubleSpinBox()
        self.spin_linear.setRange(-2.0, 2.0)
        self.spin_linear.setSingleStep(0.1)
        layout.addWidget(self.spin_linear, 0, 1)

        layout.addWidget(QLabel("Angular Speed (rad/s):"), 1, 0)
        self.spin_angular = QDoubleSpinBox()
        self.spin_angular.setRange(-3.0, 3.0)
        self.spin_angular.setSingleStep(0.1)
        layout.addWidget(self.spin_angular, 1, 1)

        self.btn_drive = QPushButton("Send Drive Command")
        self.btn_drive.clicked.connect(self.on_send_diff_drive)
        layout.addWidget(self.btn_drive, 2, 0, 1, 2)

        return box

    def _create_estop_box(self) -> QGroupBox:
        box = QGroupBox("Safety & Override")
        layout = QVBoxLayout(box)

        self.btn_estop = QPushButton("EMERGENCY STOP (SPACE)")
        self.btn_estop.setStyleSheet("""
            QPushButton { 
                background-color: #f38ba8; 
                color: #11111b; 
                font-size: 16px; 
                font-weight: bold; 
                padding: 15px; 
            }
            QPushButton:hover { background-color: #eba0ac; }
        """)
        self.btn_estop.clicked.connect(self.trigger_emergency_stop)
        layout.addWidget(self.btn_estop)

        self.btn_reset_estop = QPushButton("Reset Emergency Stop")
        self.btn_reset_estop.setStyleSheet("""
            QPushButton { 
                background-color: #a6e3a1; 
                color: #11111b; 
                font-size: 13px; 
                font-weight: bold; 
                padding: 8px; 
            }
            QPushButton:hover { background-color: #94e2d5; }
        """)
        self.btn_reset_estop.clicked.connect(self.reset_emergency_stop)
        layout.addWidget(self.btn_reset_estop)

        return box

    def _create_encoder_telemetry_box(self) -> QGroupBox:
        box = QGroupBox("Wheel Encoder Feedback (/wheel_encoder_Rev)")
        layout = QGridLayout(box)

        self.lbl_enc_timestamp = QLabel("Timestamp: --.--- s")
        layout.addWidget(self.lbl_enc_timestamp, 0, 0, 1, 3)

        layout.addWidget(QLabel("<b>Metric</b>"), 1, 0)
        layout.addWidget(QLabel("<b>Right Wheel</b>"), 1, 1)
        layout.addWidget(QLabel("<b>Left Wheel</b>"), 1, 2)

        layout.addWidget(QLabel("Position (rad):"), 2, 0)
        self.lbl_right_pos = QLabel("0.000")
        self.lbl_left_pos  = QLabel("0.000")
        layout.addWidget(self.lbl_right_pos, 2, 1)
        layout.addWidget(self.lbl_left_pos, 2, 2)

        layout.addWidget(QLabel("Velocity (rad/s):"), 3, 0)
        self.lbl_right_vel = QLabel("0.000")
        self.lbl_left_vel  = QLabel("0.000")
        layout.addWidget(self.lbl_right_vel, 3, 1)
        layout.addWidget(self.lbl_left_vel, 3, 2)

        return box

    def _create_imu_telemetry_box(self) -> QGroupBox:
        box = QGroupBox("IMU Telemetry (/imu)")
        layout = QGridLayout(box)

        layout.addWidget(QLabel("<b>Orientation (Quat):</b>"), 0, 0)
        self.lbl_quat = QLabel("W: 1.000 | X: 0.000 | Y: 0.000 | Z: 0.000")
        layout.addWidget(self.lbl_quat, 0, 1)

        layout.addWidget(QLabel("<b>Gyro (rad/s):</b>"), 1, 0)
        self.lbl_gyro = QLabel("X: 0.000 | Y: 0.000 | Z: 0.000")
        layout.addWidget(self.lbl_gyro, 1, 1)

        layout.addWidget(QLabel("<b>Accel (m/s²):</b>"), 2, 0)
        self.lbl_accel = QLabel("X: 0.000 | Y: 0.000 | Z: 0.000")
        layout.addWidget(self.lbl_accel, 2, 1)

        return box

    def on_send_direct_velocities(self):
        #if self.is_e_stopped:
         #   return
        self.target_right = self.spin_right_vel.value()
        self.target_left = self.spin_left_vel.value()

    def on_send_diff_drive(self):
        #if self.is_e_stopped:
         #  return
        v = self.spin_linear.value()
        w = self.spin_angular.value()
        wheel_base = 0.8
        wheel_radius = 0.3

        self.target_right = (v + (w * wheel_base / 2.0)) / wheel_radius
        self.target_left  = (v - (w * wheel_base / 2.0)) / wheel_radius

        self.spin_right_vel.setValue(self.target_right)
        self.spin_left_vel.setValue(self.target_left)

    def publish_current_velocities(self):
        """Timer callback to continuously publish setpoints."""
        self.ros_node.send_wheel_velocities(self.target_right, self.target_left)
        print(self.target_right, " ", self.target_left)

    def trigger_emergency_stop(self):
        self.is_e_stopped = True
        self.target_right = 0.0
        self.target_left = 0.0
        self.spin_right_vel.setValue(0.0)
        self.spin_left_vel.setValue(0.0)
        self.spin_linear.setValue(0.0)
        self.spin_angular.setValue(0.0)
        # Publish immediately on emergency
        self.publish_current_velocities()

    def reset_emergency_stop(self):
        self.is_e_stopped = False

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Space:
            self.trigger_emergency_stop()

    def update_encoder_display(self, data: dict):
        self.lbl_right_pos.setText(f"{data['right_pos']:.3f}")
        self.lbl_left_pos.setText(f"{data['left_pos']:.3f}")
        self.lbl_right_vel.setText(f"{data['right_vel']:.3f}")
        self.lbl_left_vel.setText(f"{data['left_vel']:.3f}")
        self.lbl_enc_timestamp.setText(f"Timestamp: {data['timestamp']:.3f} s")

    def update_imu_display(self, data: dict):
        self.lbl_quat.setText(
            f"W: {data['qw']:.3f} | X: {data['qx']:.3f} | Y: {data['qy']:.3f} | Z: {data['qz']:.3f}"
        )
        self.lbl_gyro.setText(
            f"X: {data['gx']:.3f} | Y: {data['gy']:.3f} | Z: {data['gz']:.3f}"
        )
        self.lbl_accel.setText(
            f"X: {data['ax']:.3f} | Y: {data['ay']:.3f} | Z: {data['az']:.3f}"
        )


# ============================================================================
# Main Entry Point
# ============================================================================
def main():
    rclpy.init(args=sys.argv)
    
    app = QApplication(sys.argv)
    signals = TelemetrySignals()
    ros_node = RoverGuiNode(signals)
    gui = RoverDashboard(ros_node, signals)

    ros_thread = RosWorkerThread(ros_node)
    ros_thread.start()

    gui.show()

    exit_code = app.exec_()
    ros_thread.stop()
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
