# import sys
# import rclpy
# from rclpy.node import Node
# from std_msgs.msg import Float32MultiArray, Float64MultiArray, Int32MultiArray
# from sensor_msgs.msg import Imu

# from PyQt5.QtWidgets import (
#     QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
#     QGridLayout, QGroupBox, QLabel, QDoubleSpinBox, QPushButton, QSlider, QFrame
# )
# from PyQt5.QtCore import QThread, pyqtSignal, QObject, Qt, QTimer
# from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy


# # ============================================================================
# # PyQt Signal Bridge
# # ============================================================================
# class TelemetrySignals(QObject):
#     """Bridge object that holds PyQt signals to pass data across threads safely."""
#     encoder_signal = pyqtSignal(dict)
#     imu_signal = pyqtSignal(dict)


# # ============================================================================
# # ROS 2 Worker Thread
# # ============================================================================
# class RosWorkerThread(QThread):
#     """Worker thread running rclpy spin loop to avoid blocking Qt GUI event loop."""
    
#     def __init__(self, node: Node):
#         super().__init__()
#         self.node = node

#     def run(self):
#         rclpy.spin(self.node)

#     def stop(self):
#         self.node.destroy_node()
#         if rclpy.ok():
#             rclpy.shutdown()
#         self.quit()
#         self.wait()


# # ============================================================================
# # High-Level ROS 2 Node Interface (Rover + Drilling)
# # ============================================================================
# class CombinedSystemNode(Node):
#     """ROS 2 Node handling Rover telemetry, Rover commands, and Drilling commands."""

#     def __init__(self, signals: TelemetrySignals):
#         super().__init__('combined_system_node')
#         self.signals = signals

#         # ---------------- Rover ROS 2 Interfaces ----------------
#         command_qos = QoSProfile(
#             reliability=ReliabilityPolicy.BEST_EFFORT,
#             durability=DurabilityPolicy.VOLATILE,
#             history=HistoryPolicy.KEEP_LAST,
#             depth=10
#         )

#         self.cmd_pub = self.create_publisher(
#             Float32MultiArray,
#             '/Wheel_RadPerSec',
#             command_qos
#         )

#         self.encoder_sub = self.create_subscription(
#             Float64MultiArray,
#             '/wheel_encoder_Rev',
#             self._encoder_cb,
#             10
#         )

#         self.imu_sub = self.create_subscription(
#             Imu,
#             '/imu',
#             self._imu_cb,
#             10
#         )

#         # ---------------- Drilling ROS 2 Interfaces ----------------
#         self.drill_pub = self.create_publisher(
#             Int32MultiArray,
#             '/drilling/motors_cmd',
#             10
#         )

#         # Internal state for drilling motors
#         self.platform_motor = 0
#         self.auger_motor = 0
#         self.servo_angle = 0

#         # Drilling 5 Hz Timer (200 ms)
#         self.drill_timer = self.create_timer(0.2, self.publish_drill_commands)

#     # Rover Methods
#     def send_wheel_velocities(self, right_cmd: float, left_cmd: float):
#         msg = Float32MultiArray()
#         msg.data = [float(right_cmd), float(left_cmd)]
#         self.cmd_pub.publish(msg)

#     def _encoder_cb(self, msg: Float64MultiArray):
#         if len(msg.data) >= 5:
#             telemetry = {
#                 'right_pos': msg.data[0],
#                 'left_pos': msg.data[1],
#                 'right_vel': msg.data[2],
#                 'left_vel': msg.data[3],
#                 'timestamp': msg.data[4]
#             }
#             self.signals.encoder_signal.emit(telemetry)

#     def _imu_cb(self, msg: Imu):
#         telemetry = {
#             'qw': msg.orientation.w,
#             'qx': msg.orientation.x,
#             'qy': msg.orientation.y,
#             'qz': msg.orientation.z,
#             'gx': msg.angular_velocity.x,
#             'gy': msg.angular_velocity.y,
#             'gz': msg.angular_velocity.z,
#             'ax': msg.linear_acceleration.x,
#             'ay': msg.linear_acceleration.y,
#             'az': msg.linear_acceleration.z
#         }
#         self.signals.imu_signal.emit(telemetry)

#     # Drilling Methods
#     def publish_drill_commands(self):
#         msg = Int32MultiArray()
#         msg.data = [
#             int(self.platform_motor),
#             int(self.auger_motor),
#             int(self.servo_angle)
#         ]
#         self.drill_pub.publish(msg)


# # ============================================================================
# # Drilling Motor Control Widget (Converted from Tkinter to PyQt5)
# # ============================================================================
# class DrillingControlWidget(QGroupBox):
#     def __init__(self, ros_node: CombinedSystemNode):
#         super().__init__("Drilling Motor Control")
#         self.ros_node = ros_node
#         self.init_ui()

#     def init_ui(self):
#         layout = QVBoxLayout(self)

#         # Platform Motor Controls
#         self.platform_slider, self.platform_val_label = self._create_motor_row(
#             layout, "Platform motor:", -1023, 1023, 0, self.on_platform_changed, self.stop_platform
#         )

#         # Auger Motor Controls
#         self.auger_slider, self.auger_val_label = self._create_motor_row(
#             layout, "Auger motor:", -1023, 1023, 0, self.on_auger_changed, self.stop_auger
#         )

#         # Servo Angle Controls
#         self.servo_slider, self.servo_val_label = self._create_motor_row(
#             layout, "Servo Angle:", 0, 180, 0, self.on_servo_changed, self.stop_servo
#         )

#         # Bottom Actions Row
#         action_layout = QHBoxLayout()
        
#         btn_reset = QPushButton("RESET ALL")
#         btn_reset.setStyleSheet("""
#             QPushButton { 
#                 background-color: #333333; 
#                 color: #ffffff; 
#                 font-size: 14px; 
#                 font-weight: bold; 
#                 padding: 10px; 
#             }
#             QPushButton:hover { background-color: #555555; }
#         """)
#         btn_reset.clicked.connect(self.reset_all)
#         action_layout.addWidget(btn_reset)

#         lbl_status = QLabel("Publishing: /drilling/motors_cmd  •  5 Hz")
#         lbl_status.setStyleSheet("color: #aaaaaa; font-size: 13px;")
#         lbl_status.setAlignment(Qt.AlignCenter)
#         action_layout.addWidget(lbl_status)

#         layout.addLayout(action_layout)

#     def _create_motor_row(self, parent_layout, label_text, min_val, max_val, default_val, change_cb, stop_cb):
#         row_layout = QHBoxLayout()

#         lbl_name = QLabel(label_text)
#         lbl_name.setFixedWidth(130)
#         lbl_name.setStyleSheet("font-size: 14px; font-weight: bold; color: #ffffff;")
#         row_layout.addWidget(lbl_name)

#         slider = QSlider(Qt.Horizontal)
#         slider.setRange(min_val, max_val)
#         slider.setValue(default_val)
#         slider.setStyleSheet("""
#             QSlider::groove:horizontal { height: 8px; background: #2d2d2d; border-radius: 4px; }
#             QSlider::sub-page:horizontal { background: #4caf50; border-radius: 4px; }
#             QSlider::handle:horizontal { background: #ffffff; width: 16px; margin-top: -4px; margin-bottom: -4px; border-radius: 8px; }
#         """)
#         slider.valueChanged.connect(change_cb)
#         row_layout.addWidget(slider)

#         lbl_val = QLabel(str(default_val))
#         lbl_val.setFixedWidth(60)
#         lbl_val.setAlignment(Qt.AlignCenter)
#         lbl_val.setStyleSheet("font-size: 14px; font-weight: bold; color: #4caf50;")
#         row_layout.addWidget(lbl_val)

#         btn_stop = QPushButton("STOP")
#         btn_stop.setFixedWidth(80)
#         btn_stop.setStyleSheet("""
#             QPushButton { 
#                 background-color: #d32f2f; 
#                 color: #ffffff; 
#                 font-weight: bold; 
#                 padding: 6px; 
#             }
#             QPushButton:hover { background-color: #f44336; }
#         """)
#         btn_stop.clicked.connect(stop_cb)
#         row_layout.addWidget(btn_stop)

#         parent_layout.addLayout(row_layout)
#         return slider, lbl_val

#     def on_platform_changed(self, value):
#         self.ros_node.platform_motor = value
#         self.platform_val_label.setText(str(value))

#     def on_auger_changed(self, value):
#         self.ros_node.auger_motor = value
#         self.auger_val_label.setText(str(value))

#     def on_servo_changed(self, value):
#         self.ros_node.servo_angle = value
#         self.servo_val_label.setText(str(value))

#     def stop_platform(self):
#         self.platform_slider.setValue(0)
#         self.on_platform_changed(0)

#     def stop_auger(self):
#         self.auger_slider.setValue(0)
#         self.on_auger_changed(0)

#     def stop_servo(self):
#         self.servo_slider.setValue(0)
#         self.on_servo_changed(0)

#     def reset_all(self):
#         self.stop_platform()
#         self.stop_auger()
#         self.stop_servo()


# # ============================================================================
# # Main Combined Application Window
# # ============================================================================
# class CombinedDashboard(QMainWindow):
#     """Main Control Panel Window containing Rover (Top) and Drill (Bottom)."""

#     def __init__(self, ros_node: CombinedSystemNode, signals: TelemetrySignals):
#         super().__init__()
#         self.ros_node = ros_node
#         self.signals = signals
#         self.is_e_stopped = False
        
#         self.target_right = 0.0
#         self.target_left = 0.0
        
#         self.init_ui()

#         # Connect telemetry signals to GUI update callbacks
#         self.signals.encoder_signal.connect(self.update_encoder_display)
#         self.signals.imu_signal.connect(self.update_imu_display)

#         # Setup continuous 20 Hz publishing timer for Rover wheel speeds
#         self.pub_timer = QTimer(self)
#         self.pub_timer.timeout.connect(self.publish_current_velocities)
#         self.pub_timer.start(50)

#     def init_ui(self):
#         self.setWindowTitle("Combined Mission Control: Rover & Drilling System")
#         self.resize(1100, 950)
#         self.setStyleSheet("""
#             QMainWindow { background-color: #1e1e2e; }
#             QGroupBox { 
#                 color: #cdd6f4; 
#                 font-weight: bold; 
#                 border: 1px solid #45475a; 
#                 border-radius: 6px; 
#                 margin-top: 10px; 
#                 font-size: 14px;
#             }
#             QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }
#             QLabel { color: #cdd6f4; font-size: 13px; }
#             QPushButton { 
#                 background-color: #89b4fa; 
#                 color: #11111b; 
#                 border-radius: 4px; 
#                 font-weight: bold; 
#                 padding: 8px;
#             }
#             QPushButton:hover { background-color: #b4befe; }
#             QDoubleSpinBox { 
#                 background-color: #313244; 
#                 color: #cdd6f4; 
#                 border: 1px solid #45475a; 
#                 border-radius: 4px; 
#                 padding: 4px;
#             }
#         """)

#         central_widget = QWidget()
#         self.setCentralWidget(central_widget)
#         master_layout = QVBoxLayout(central_widget)

#         # ---------------- TOP: Rover Controls & Telemetry ----------------
#         rover_container = QWidget()
#         rover_layout = QHBoxLayout(rover_container)
#         rover_layout.setContentsMargins(0, 0, 0, 0)

#         rover_left = QVBoxLayout()
#         rover_left.addWidget(self._create_velocity_command_box())
#         rover_left.addWidget(self._create_differential_drive_box())
#         rover_left.addWidget(self._create_estop_box())
#         rover_layout.addLayout(rover_left, stretch=4)

#         rover_right = QVBoxLayout()
#         rover_right.addWidget(self._create_encoder_telemetry_box())
#         rover_right.addWidget(self._create_imu_telemetry_box())
#         rover_layout.addLayout(rover_right, stretch=6)

#         master_layout.addWidget(rover_container)

#         # Horizontal Separator Line
#         line = QFrame()
#         line.setFrameShape(QFrame.HLine)
#         line.setFrameShadow(QFrame.Sunken)
#         line.setStyleSheet("background-color: #45475a;")
#         master_layout.addWidget(line)

#         # ---------------- BOTTOM: Drilling Motor Controls ----------------
#         self.drill_widget = DrillingControlWidget(self.ros_node)
#         master_layout.addWidget(self.drill_widget)

#     # --- Rover Sub-components ---
#     def _create_velocity_command_box(self) -> QGroupBox:
#         box = QGroupBox("Direct Wheel Velocity Commands (rad/s)")
#         layout = QGridLayout(box)

#         layout.addWidget(QLabel("Right Wheel Target:"), 0, 0)
#         self.spin_right_vel = QDoubleSpinBox()
#         self.spin_right_vel.setRange(-30.0, 30.0)
#         self.spin_right_vel.setSingleStep(0.5)
#         layout.addWidget(self.spin_right_vel, 0, 1)

#         layout.addWidget(QLabel("Left Wheel Target:"), 1, 0)
#         self.spin_left_vel = QDoubleSpinBox()
#         self.spin_left_vel.setRange(-30.0, 30.0)
#         self.spin_left_vel.setSingleStep(0.5)
#         layout.addWidget(self.spin_left_vel, 1, 1)

#         self.btn_send_vel = QPushButton("Publish Velocities")
#         self.btn_send_vel.clicked.connect(self.on_send_direct_velocities)
#         layout.addWidget(self.btn_send_vel, 2, 0, 1, 2)

#         return box

#     def _create_differential_drive_box(self) -> QGroupBox:
#         box = QGroupBox("Rover Differential Drive Controls")
#         layout = QGridLayout(box)

#         layout.addWidget(QLabel("Linear Speed (m/s):"), 0, 0)
#         self.spin_linear = QDoubleSpinBox()
#         self.spin_linear.setRange(-2.0, 2.0)
#         self.spin_linear.setSingleStep(0.1)
#         layout.addWidget(self.spin_linear, 0, 1)

#         layout.addWidget(QLabel("Angular Speed (rad/s):"), 1, 0)
#         self.spin_angular = QDoubleSpinBox()
#         self.spin_angular.setRange(-3.0, 3.0)
#         self.spin_angular.setSingleStep(0.1)
#         layout.addWidget(self.spin_angular, 1, 1)

#         self.btn_drive = QPushButton("Send Drive Command")
#         self.btn_drive.clicked.connect(self.on_send_diff_drive)
#         layout.addWidget(self.btn_drive, 2, 0, 1, 2)

#         return box

#     def _create_estop_box(self) -> QGroupBox:
#         box = QGroupBox("Safety & Override")
#         layout = QVBoxLayout(box)

#         self.btn_estop = QPushButton("EMERGENCY STOP (SPACE)")
#         self.btn_estop.setStyleSheet("""
#             QPushButton { 
#                 background-color: #f38ba8; 
#                 color: #11111b; 
#                 font-size: 16px; 
#                 font-weight: bold; 
#                 padding: 12px; 
#             }
#             QPushButton:hover { background-color: #eba0ac; }
#         """)
#         self.btn_estop.clicked.connect(self.trigger_emergency_stop)
#         layout.addWidget(self.btn_estop)

#         self.btn_reset_estop = QPushButton("Reset Emergency Stop")
#         self.btn_reset_estop.setStyleSheet("""
#             QPushButton { 
#                 background-color: #a6e3a1; 
#                 color: #11111b; 
#                 font-size: 13px; 
#                 font-weight: bold; 
#                 padding: 8px; 
#             }
#             QPushButton:hover { background-color: #94e2d5; }
#         """)
#         self.btn_reset_estop.clicked.connect(self.reset_emergency_stop)
#         layout.addWidget(self.btn_reset_estop)

#         return box

#     def _create_encoder_telemetry_box(self) -> QGroupBox:
#         box = QGroupBox("Wheel Encoder Feedback (/wheel_encoder_Rev)")
#         layout = QGridLayout(box)

#         self.lbl_enc_timestamp = QLabel("Timestamp: --.--- s")
#         layout.addWidget(self.lbl_enc_timestamp, 0, 0, 1, 3)

#         layout.addWidget(QLabel("<b>Metric</b>"), 1, 0)
#         layout.addWidget(QLabel("<b>Right Wheel</b>"), 1, 1)
#         layout.addWidget(QLabel("<b>Left Wheel</b>"), 1, 2)

#         layout.addWidget(QLabel("Position (rad):"), 2, 0)
#         self.lbl_right_pos = QLabel("0.000")
#         self.lbl_left_pos  = QLabel("0.000")
#         layout.addWidget(self.lbl_right_pos, 2, 1)
#         layout.addWidget(self.lbl_left_pos, 2, 2)

#         layout.addWidget(QLabel("Velocity (rad/s):"), 3, 0)
#         self.lbl_right_vel = QLabel("0.000")
#         self.lbl_left_vel  = QLabel("0.000")
#         layout.addWidget(self.lbl_right_vel, 3, 1)
#         layout.addWidget(self.lbl_left_vel, 3, 2)

#         return box

#     def _create_imu_telemetry_box(self) -> QGroupBox:
#         box = QGroupBox("IMU Telemetry (/imu)")
#         layout = QGridLayout(box)

#         layout.addWidget(QLabel("<b>Orientation (Quat):</b>"), 0, 0)
#         self.lbl_quat = QLabel("W: 1.000 | X: 0.000 | Y: 0.000 | Z: 0.000")
#         layout.addWidget(self.lbl_quat, 0, 1)

#         layout.addWidget(QLabel("<b>Gyro (rad/s):</b>"), 1, 0)
#         self.lbl_gyro = QLabel("X: 0.000 | Y: 0.000 | Z: 0.000")
#         layout.addWidget(self.lbl_gyro, 1, 1)

#         layout.addWidget(QLabel("<b>Accel (m/s²):</b>"), 2, 0)
#         self.lbl_accel = QLabel("X: 0.000 | Y: 0.000 | Z: 0.000")
#         layout.addWidget(self.lbl_accel, 2, 1)

#         return box

#     # --- Callbacks ---
#     def on_send_direct_velocities(self):
#         self.target_right = self.spin_right_vel.value()
#         self.target_left = self.spin_left_vel.value()

#     def on_send_diff_drive(self):
#         v = self.spin_linear.value()
#         w = self.spin_angular.value()
#         wheel_base = 0.8
#         wheel_radius = 0.3

#         self.target_right = (v + (w * wheel_base / 2.0)) / wheel_radius
#         self.target_left  = (v - (w * wheel_base / 2.0)) / wheel_radius

#         self.spin_right_vel.setValue(self.target_right)
#         self.spin_left_vel.setValue(self.target_left)

#     def publish_current_velocities(self):
#         self.ros_node.send_wheel_velocities(self.target_right, self.target_left)

#     def trigger_emergency_stop(self):
#         self.is_e_stopped = True
#         self.target_right = 0.0
#         self.target_left = 0.0
#         self.spin_right_vel.setValue(0.0)
#         self.spin_left_vel.setValue(0.0)
#         self.spin_linear.setValue(0.0)
#         self.spin_angular.setValue(0.0)
#         self.publish_current_velocities()
#         self.drill_widget.reset_all()

#     def reset_emergency_stop(self):
#         self.is_e_stopped = False

#     def keyPressEvent(self, event):
#         if event.key() == Qt.Key_Space:
#             self.trigger_emergency_stop()

#     def update_encoder_display(self, data: dict):
#         self.lbl_right_pos.setText(f"{data['right_pos']:.3f}")
#         self.lbl_left_pos.setText(f"{data['left_pos']:.3f}")
#         self.lbl_right_vel.setText(f"{data['right_vel']:.3f}")
#         self.lbl_left_vel.setText(f"{data['left_vel']:.3f}")
#         self.lbl_enc_timestamp.setText(f"Timestamp: {data['timestamp']:.3f} s")

#     def update_imu_display(self, data: dict):
#         self.lbl_quat.setText(
#             f"W: {data['qw']:.3f} | X: {data['qx']:.3f} | Y: {data['qy']:.3f} | Z: {data['qz']:.3f}"
#         )
#         self.lbl_gyro.setText(
#             f"X: {data['gx']:.3f} | Y: {data['gy']:.3f} | Z: {data['gz']:.3f}"
#         )
#         self.lbl_accel.setText(
#             f"X: {data['ax']:.3f} | Y: {data['ay']:.3f} | Z: {data['az']:.3f}"
#         )


# # ============================================================================
# # Entry Point
# # ============================================================================
# def main():
#     rclpy.init(args=sys.argv)
    
#     app = QApplication(sys.argv)
#     signals = TelemetrySignals()
#     ros_node = CombinedSystemNode(signals)
#     gui = CombinedDashboard(ros_node, signals)

#     ros_thread = RosWorkerThread(ros_node)
#     ros_thread.start()

#     gui.show()

#     exit_code = app.exec_()
#     ros_thread.stop()
#     sys.exit(exit_code)


# if __name__ == '__main__':
#     main()

import sys
import tkinter as tk
from tkinter import ttk
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32MultiArray, Float64MultiArray, Int32MultiArray
from sensor_msgs.msg import Imu
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy


# ============================================================================
# High-Level Combined ROS 2 Node Interface
# ============================================================================
class CombinedSystemNode(Node):
    """ROS 2 Node handling Rover telemetry, Rover commands, and Drilling commands."""

    def __init__(self, gui_callback_bridge):
        super().__init__('combined_system_node')
        self.gui_bridge = gui_callback_bridge

        # --- Rover Publishers & Subscribers ---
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

        # --- Drilling Publishers ---
        self.drill_pub = self.create_publisher(
            Int32MultiArray,
            '/drilling/motors_cmd',
            10
        )

        # State Variables
        self.platform_motor = 0
        self.auger_motor = 0
        self.servo_angle = 0

        # Drilling Timer (5 Hz = 200 ms)
        self.drill_timer = self.create_timer(0.2, self.publish_drill_commands)

    # Rover Methods
    def send_wheel_velocities(self, right_cmd: float, left_cmd: float):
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
            self.gui_bridge.update_encoder_display(telemetry)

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
        self.gui_bridge.update_imu_display(telemetry)

    # Drilling Methods
    def publish_drill_commands(self):
        msg = Int32MultiArray()
        msg.data = [
            int(self.platform_motor),
            int(self.auger_motor),
            int(self.servo_angle)
        ]
        self.drill_pub.publish(msg)


# ============================================================================
# Main Tkinter Combined Dashboard
# ============================================================================
class CombinedDashboardGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Combined Mission Control: Rover & Drilling System")
        self.root.geometry("1000x950")
        self.root.configure(bg="#1e1e2e")

        # Color Palette
        self.bg = "#1e1e2e"
        self.fg = "#cdd6f4"
        self.card_bg = "#313244"
        self.accent_blue = "#89b4fa"
        self.green = "#4caf50"
        self.stop_red = "#d32f2f"

        # Rover Command State
        self.target_right = 0.0
        self.target_left = 0.0

        # Create ROS 2 Node with reference to GUI for telemetry callbacks
        self.ros_node = CombinedSystemNode(self)

        self.init_ui()

        # Key Bindings
        self.root.bind('<space>', lambda e: self.trigger_emergency_stop())

        # Start 20 Hz Continuous Rover Velocity Publishing Loop
        self.publish_rover_velocities_loop()

        # Handle Graceful Exit
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def init_ui(self):
        # Master Scrollable / Vertically Packed Container
        main_frame = tk.Frame(self.root, bg=self.bg, padx=15, pady=15)
        main_frame.pack(fill="both", expand=True)

        # ====================================================
        # TOP: ROVER CONTROL & TELEMETRY PANEL
        # ====================================================
        rover_frame = tk.LabelFrame(
            main_frame, text=" ROVER MISSION CONTROL ", font=("Arial", 12, "bold"),
            bg=self.bg, fg=self.accent_blue, bd=1, relief="solid", padx=10, pady=10
        )
        rover_frame.pack(fill="x", pady=(0, 10))

        rover_grid = tk.Frame(rover_frame, bg=self.bg)
        rover_grid.pack(fill="x")

        # --- Left Column: Controls ---
        ctrl_column = tk.Frame(rover_grid, bg=self.bg)
        ctrl_column.pack(side="left", fill="both", expand=True, padx=(0, 10))

        # Direct Velocity Controls with Sliders (-2.00 to 2.00 rad/s)
        vel_box = tk.LabelFrame(ctrl_column, text=" Direct Wheel Target (rad/s) ", font=("Arial", 10, "bold"), bg=self.bg, fg=self.fg)
        vel_box.pack(fill="x", pady=5)

        # Right Wheel
        f_rw = tk.Frame(vel_box, bg=self.bg)
        f_rw.pack(fill="x", padx=5, pady=5)
        tk.Label(f_rw, text="Right Wheel:", bg=self.bg, fg=self.fg, width=12, anchor="w").pack(side="left")
        self.slider_right = tk.Scale(
            f_rw, from_=-2.0, to=2.0, resolution=0.01, orient="horizontal",
            bg=self.card_bg, fg=self.fg, troughcolor="#45475a", highlightthickness=0,
            command=self.on_right_slider
        )
        self.slider_right.set(0.0)
        self.slider_right.pack(side="left", fill="x", expand=True, padx=5)

        # Left Wheel
        f_lw = tk.Frame(vel_box, bg=self.bg)
        f_lw.pack(fill="x", padx=5, pady=5)
        tk.Label(f_lw, text="Left Wheel:", bg=self.bg, fg=self.fg, width=12, anchor="w").pack(side="left")
        self.slider_left = tk.Scale(
            f_lw, from_=-2.0, to=2.0, resolution=0.01, orient="horizontal",
            bg=self.card_bg, fg=self.fg, troughcolor="#45475a", highlightthickness=0,
            command=self.on_left_slider
        )
        self.slider_left.set(0.0)
        self.slider_left.pack(side="left", fill="x", expand=True, padx=5)

        # Differential Drive Box
        diff_box = tk.LabelFrame(ctrl_column, text=" Differential Drive Controls ", font=("Arial", 10, "bold"), bg=self.bg, fg=self.fg)
        diff_box.pack(fill="x", pady=5)

        f_lin = tk.Frame(diff_box, bg=self.bg)
        f_lin.pack(fill="x", padx=5, pady=2)
        tk.Label(f_lin, text="Linear (m/s):", bg=self.bg, fg=self.fg, width=15, anchor="w").pack(side="left")
        self.spin_linear = ttk.Spinbox(f_lin, from_=-2.0, to=2.0, increment=0.1, width=8)
        self.spin_linear.set(0.0)
        self.spin_linear.pack(side="left")

        f_ang = tk.Frame(diff_box, bg=self.bg)
        f_ang.pack(fill="x", padx=5, pady=2)
        tk.Label(f_ang, text="Angular (rad/s):", bg=self.bg, fg=self.fg, width=15, anchor="w").pack(side="left")
        self.spin_angular = ttk.Spinbox(f_ang, from_=-3.0, to=3.0, increment=0.1, width=8)
        self.spin_angular.set(0.0)
        self.spin_angular.pack(side="left")

        btn_drive = tk.Button(
            diff_box, text="Send Drive Command", bg=self.accent_blue, fg="#11111b",
            font=("Arial", 9, "bold"), command=self.on_send_diff_drive
        )
        btn_drive.pack(fill="x", padx=5, pady=5)

        # E-STOP
        btn_estop = tk.Button(
            ctrl_column, text="EMERGENCY STOP (SPACE)", bg="#f38ba8", fg="#11111b",
            font=("Arial", 11, "bold"), command=self.trigger_emergency_stop, pady=8
        )
        btn_estop.pack(fill="x", pady=(5, 0))

        # --- Right Column: Telemetry ---
        telem_column = tk.Frame(rover_grid, bg=self.bg)
        telem_column.pack(side="right", fill="both", expand=True)

        # Encoder Telemetry
        enc_box = tk.LabelFrame(telem_column, text=" Encoder Telemetry (/wheel_encoder_Rev) ", font=("Arial", 10, "bold"), bg=self.bg, fg=self.fg)
        enc_box.pack(fill="x", pady=5)

        self.lbl_enc_ts = tk.Label(enc_box, text="Timestamp: --.--- s", bg=self.bg, fg="#aaaaaa")
        self.lbl_enc_ts.pack(anchor="w", padx=5)

        self.lbl_right_pos = tk.Label(enc_box, text="Right Pos: 0.000 rad | Vel: 0.000 rad/s", bg=self.bg, fg=self.fg)
        self.lbl_right_pos.pack(anchor="w", padx=5)

        self.lbl_left_pos = tk.Label(enc_box, text="Left Pos:  0.000 rad | Vel: 0.000 rad/s", bg=self.bg, fg=self.fg)
        self.lbl_left_pos.pack(anchor="w", padx=5)

        # IMU Telemetry
        imu_box = tk.LabelFrame(telem_column, text=" IMU Telemetry (/imu) ", font=("Arial", 10, "bold"), bg=self.bg, fg=self.fg)
        imu_box.pack(fill="x", pady=5)

        self.lbl_imu_quat = tk.Label(imu_box, text="Quat: W: 1.000 | X: 0.000 | Y: 0.000 | Z: 0.000", bg=self.bg, fg=self.fg)
        self.lbl_imu_quat.pack(anchor="w", padx=5)

        self.lbl_imu_gyro = tk.Label(imu_box, text="Gyro: X: 0.000 | Y: 0.000 | Z: 0.000", bg=self.bg, fg=self.fg)
        self.lbl_imu_gyro.pack(anchor="w", padx=5)

        self.lbl_imu_accel = tk.Label(imu_box, text="Accel: X: 0.000 | Y: 0.000 | Z: 0.000", bg=self.bg, fg=self.fg)
        self.lbl_imu_accel.pack(anchor="w", padx=5)

        # ====================================================
        # BOTTOM: DRILLING MOTOR CONTROL PANEL
        # ====================================================
        drill_frame = tk.LabelFrame(
            main_frame, text=" DRILLING MOTOR CONTROL ", font=("Arial", 12, "bold"),
            bg=self.bg, fg=self.green, bd=1, relief="solid", padx=10, pady=10
        )
        drill_frame.pack(fill="x", pady=(10, 0))

        # Platform Motor
        self.platform_slider, self.platform_val = self.create_drill_row(
            drill_frame, "Platform motor:", -1023, 1023, 0, self.platform_changed, self.stop_platform
        )

        # Auger Motor
        self.auger_slider, self.auger_val = self.create_drill_row(
            drill_frame, "Auger motor:", -1023, 1023, 0, self.auger_changed, self.stop_auger
        )

        # Servo Angle
        self.servo_slider, self.servo_val = self.create_drill_row(
            drill_frame, "Servo Angle:", 0, 180, 0, self.servo_changed, self.stop_servo
        )

        # Drilling Reset & Status
        drill_bottom = tk.Frame(drill_frame, bg=self.bg)
        drill_bottom.pack(fill="x", pady=(10, 0))

        btn_reset = tk.Button(
            drill_bottom, text="RESET ALL DRILL MOTORS", font=("Arial", 10, "bold"),
            bg="#333333", fg="#ffffff", command=self.reset_all_drill
        )
        btn_reset.pack(side="left", padx=5)

        lbl_status = tk.Label(
            drill_bottom, text="Publishing: /drilling/motors_cmd • 5 Hz",
            font=("Arial", 10), bg=self.bg, fg="#aaaaaa"
        )
        lbl_status.pack(side="right", padx=5)

    def create_drill_row(self, parent, label_text, min_v, max_v, default_v, change_cb, stop_cb):
        frame = tk.Frame(parent, bg=self.bg)
        frame.pack(fill="x", pady=4)

        lbl = tk.Label(frame, text=label_text, font=("Arial", 10, "bold"), bg=self.bg, fg=self.fg, width=15, anchor="w")
        lbl.pack(side="left")

        slider = tk.Scale(
            frame, from_=min_v, to=max_v, orient="horizontal", showvalue=False,
            bg=self.card_bg, fg=self.fg, troughcolor="#555555", highlightthickness=0,
            activebackground=self.green, command=change_cb
        )
        slider.set(default_v)
        slider.pack(side="left", fill="x", expand=True, padx=10)

        val_lbl = tk.Label(frame, text=str(default_v), font=("Arial", 10, "bold"), bg=self.bg, fg=self.green, width=6)
        val_lbl.pack(side="left")

        btn_stop = tk.Button(
            frame, text="STOP", font=("Arial", 9, "bold"), bg=self.stop_red, fg="#ffffff", command=stop_cb
        )
        btn_stop.pack(side="left", padx=(5, 0))

        return slider, val_lbl

    # --- Callbacks: Rover ---
    def on_right_slider(self, val):
        self.target_right = float(val)

    def on_left_slider(self, val):
        self.target_left = float(val)

    def on_send_diff_drive(self):
        try:
            v = float(self.spin_linear.get())
            w = float(self.spin_angular.get())
            wheel_base = 0.8
            wheel_radius = 0.3

            target_r = (v + (w * wheel_base / 2.0)) / wheel_radius
            target_l = (v - (w * wheel_base / 2.0)) / wheel_radius

            # Clamp between -2.0 and 2.0
            clamped_r = max(-2.0, min(2.0, target_r))
            clamped_l = max(-2.0, min(2.0, target_l))

            self.slider_right.set(clamped_r)
            self.slider_left.set(clamped_l)
        except ValueError:
            pass

    def publish_rover_velocities_loop(self):
        """Continuous timer loop (20 Hz / 50ms) to publish Rover motor commands."""
        if rclpy.ok():
            self.ros_node.send_wheel_velocities(self.target_right, self.target_left)
            self.root.after(50, self.publish_rover_velocities_loop)

    def trigger_emergency_stop(self):
        self.slider_right.set(0.0)
        self.slider_left.set(0.0)
        self.spin_linear.set(0.0)
        self.spin_angular.set(0.0)
        self.target_right = 0.0
        self.target_left = 0.0
        self.ros_node.send_wheel_velocities(0.0, 0.0)
        self.reset_all_drill()

    def update_encoder_display(self, data: dict):
        self.lbl_enc_ts.config(text=f"Timestamp: {data['timestamp']:.3f} s")
        self.lbl_right_pos.config(text=f"Right Pos: {data['right_pos']:.3f} rad | Vel: {data['right_vel']:.3f} rad/s")
        self.lbl_left_pos.config(text=f"Left Pos:  {data['left_pos']:.3f} rad | Vel: {data['left_vel']:.3f} rad/s")

    def update_imu_display(self, data: dict):
        self.lbl_imu_quat.config(text=f"Quat: W: {data['qw']:.3f} | X: {data['qx']:.3f} | Y: {data['qy']:.3f} | Z: {data['qz']:.3f}")
        self.lbl_imu_gyro.config(text=f"Gyro: X: {data['gx']:.3f} | Y: {data['gy']:.3f} | Z: {data['gz']:.3f}")
        self.lbl_imu_accel.config(text=f"Accel: X: {data['ax']:.3f} | Y: {data['ay']:.3f} | Z: {data['az']:.3f}")

    # --- Callbacks: Drilling ---
    def platform_changed(self, val):
        v = int(float(val))
        self.ros_node.platform_motor = v
        self.platform_val.config(text=str(v))

    def auger_changed(self, val):
        v = int(float(val))
        self.ros_node.auger_motor = v
        self.auger_val.config(text=str(v))

    def servo_changed(self, val):
        v = int(float(val))
        self.ros_node.servo_angle = v
        self.servo_val.config(text=str(v))

    def stop_platform(self):
        self.platform_slider.set(0)

    def stop_auger(self):
        self.auger_slider.set(0)

    def stop_servo(self):
        self.servo_slider.set(0)

    def reset_all_drill(self):
        self.stop_platform()
        self.stop_auger()
        self.stop_servo()

    def close(self):
        self.ros_node.destroy_node()
        rclpy.shutdown()
        self.root.destroy()


# ============================================================================
# Entry Point
# ============================================================================
def main():
    rclpy.init()

    root = tk.Tk()
    gui = CombinedDashboardGUI(root)

    # Non-blocking ROS 2 spinning within Tkinter loop
    def ros_spin():
        if rclpy.ok():
            rclpy.spin_once(gui.ros_node, timeout_sec=0)
            root.after(10, ros_spin)

    ros_spin()
    root.mainloop()


if __name__ == "__main__":
    main()