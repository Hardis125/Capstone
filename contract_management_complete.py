"""
Contract Management Solution - PyQt6 Desktop Application
Manages procurement workflow from Stage 1 (Intake) to Stage 2 (Processing)
with sub-stage workflow: Drafting → Negotiating → Completed

Version: 2.2 - Complete with SickKids Branding
Enhancements:
- SickKids color scheme (Dark Blue #003DA5, Light Blue #00A3E0, White)
- Enhanced email validation with format checking
- Form stays open on validation errors (data preserved)
- All original workflow features preserved
- Status-based UI control (sections unlock by stage)
- Auto-calculation and auto-fill features
"""

import sys
import json
import os
from datetime import datetime
from pathlib import Path
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QTextEdit, QComboBox, QDateEdit,
    QStackedWidget, QFormLayout, QGroupBox, QRadioButton, QButtonGroup,
    QCheckBox, QDoubleSpinBox, QSpinBox, QMessageBox, QFrame
)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QFont, QPalette, QColor


class DataManager:
    """Handles all JSON data operations"""
    
    def __init__(self):
        self.data_dir = Path("data")
        self.attachments_dir = Path("attachments")
        self._ensure_directories()
        
        self.stage1_file = self.data_dir / "stage1_tickets.json"
        self.stage2_ccs_file = self.data_dir / "stage2_ccs.json"
        self.stage2_consumables_file = self.data_dir / "stage2_consumables.json"
        
        self._ensure_files()
    
    def _ensure_directories(self):
        """Create data and attachments directories if they don't exist"""
        self.data_dir.mkdir(exist_ok=True)
        self.attachments_dir.mkdir(exist_ok=True)
    
    def _ensure_files(self):
        """Create JSON files with empty arrays if they don't exist"""
        for file_path in [self.stage1_file, self.stage2_ccs_file, self.stage2_consumables_file]:
            if not file_path.exists():
                with open(file_path, 'w') as f:
                    json.dump([], f, indent=2)
    
    def load_json(self, file_path):
        """Load data from JSON file"""
        try:
            with open(file_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading {file_path}: {e}")
            return []
    
    def save_json(self, file_path, data):
        """Save data to JSON file"""
        try:
            with open(file_path, 'w') as f:
                json.dump(data, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving {file_path}: {e}")
            return False
    
    def get_stage1_tickets(self):
        """Get all Stage 1 tickets"""
        return self.load_json(self.stage1_file)
    
    def save_stage1_ticket(self, ticket_data):
        """Save a new Stage 1 ticket"""
        tickets = self.get_stage1_tickets()
        
        # Generate unique ticket ID
        if tickets:
            last_id = max(int(t['ticket_id'].split('-')[1]) for t in tickets)
            new_id = f"TKT-{last_id + 1:04d}"
        else:
            new_id = "TKT-1001"
        
        ticket_data['ticket_id'] = new_id
        ticket_data['created_date'] = datetime.now().isoformat()
        tickets.append(ticket_data)
        
        self.save_json(self.stage1_file, tickets)
        return new_id
    
    def get_ticket_by_id(self, ticket_id):
        """Get a specific Stage 1 ticket by ID"""
        tickets = self.get_stage1_tickets()
        for ticket in tickets:
            if ticket['ticket_id'] == ticket_id:
                return ticket
        return None
    
    def get_stage2_record(self, workflow_type, ticket_id):
        """Get Stage 2 record for a specific ticket"""
        file_path = self.stage2_ccs_file if workflow_type == "Capital" else self.stage2_consumables_file
        records = self.load_json(file_path)
        
        for record in records:
            if record['ticket_id'] == ticket_id:
                return record
        return None
    
    def save_stage2_record(self, workflow_type, record_data):
        """Save or update a Stage 2 record"""
        file_path = self.stage2_ccs_file if workflow_type == "Capital" else self.stage2_consumables_file
        records = self.load_json(file_path)
        
        # Update existing or add new
        updated = False
        for i, record in enumerate(records):
            if record['ticket_id'] == record_data['ticket_id']:
                records[i] = record_data
                updated = True
                break
        
        if not updated:
            records.append(record_data)
        
        return self.save_json(file_path, records)


class StatusWidget(QWidget):
    """Status indicator and advancement widget for Stage 2 workflow"""
    
    STATUSES = ["Drafting", "Negotiating", "Completed"]
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_status = "Drafting"
        self.status_changed_callback = None
        self._init_ui()
    
    def _init_ui(self):
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Status indicators
        self.status_labels = {}
        for status in self.STATUSES:
            label = QLabel(status)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setFrameStyle(QFrame.Shape.Box | QFrame.Shadow.Raised)
            label.setMinimumWidth(120)
            label.setMinimumHeight(40)
            self.status_labels[status] = label
            layout.addWidget(label)
        
        layout.addStretch()
        
        # Advance button
        self.advance_btn = QPushButton("Advance Stage →")
        self.advance_btn.clicked.connect(self._advance_status)
        self.advance_btn.setMinimumHeight(40)
        layout.addWidget(self.advance_btn)
        
        self.setLayout(layout)
        self._update_display()
    
    def set_status(self, status):
        """Set the current status"""
        if status in self.STATUSES:
            self.current_status = status
            self._update_display()
    
    def get_status(self):
        """Get the current status"""
        return self.current_status
    
    def _update_display(self):
        """Update the visual display based on current status"""
        for status, label in self.status_labels.items():
            if status == self.current_status:
                # Current status - green
                label.setStyleSheet("""
                    background-color: #4CAF50;
                    color: white;
                    font-weight: bold;
                    border: 2px solid #2E7D32;
                    border-radius: 4px;
                    padding: 5px;
                """)
            elif self.STATUSES.index(status) < self.STATUSES.index(self.current_status):
                # Completed status - blue
                label.setStyleSheet("""
                    background-color: #2196F3;
                    color: white;
                    border: 2px solid #1565C0;
                    border-radius: 4px;
                    padding: 5px;
                """)
            else:
                # Future status - gray
                label.setStyleSheet("""
                    background-color: #E0E0E0;
                    color: #666;
                    border: 2px solid #BDBDBD;
                    border-radius: 4px;
                    padding: 5px;
                """)
        
        # Hide advance button if completed
        self.advance_btn.setVisible(self.current_status != "Completed")
    
    def _advance_status(self):
        """Advance to the next status"""
        current_index = self.STATUSES.index(self.current_status)
        if current_index < len(self.STATUSES) - 1:
            self.current_status = self.STATUSES[current_index + 1]
            self._update_display()
            
            # Trigger callback if set
            if self.status_changed_callback:
                self.status_changed_callback(self.current_status)
    
    def connect_status_changed(self, callback):
        """Connect a callback for when status changes"""
        self.status_changed_callback = callback


class HomeScreen(QWidget):
    """Home screen with navigation options"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(20)
        
        # SickKids branded header
        header_widget = QWidget()
        header_widget.setStyleSheet("""
            background-color: #003DA5;
            border-radius: 10px;
            padding: 20px;
        """)
        header_layout = QVBoxLayout(header_widget)
        
        # Title
        title = QLabel("Contract Management Solution")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_font = QFont()
        title_font.setPointSize(24)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setStyleSheet("color: white; background-color: transparent;")
        header_layout.addWidget(title)
        
        # Subtitle
        subtitle = QLabel("SickKids Procurement Management System • v2.2")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle_font = QFont()
        subtitle_font.setPointSize(11)
        subtitle.setFont(subtitle_font)
        subtitle.setStyleSheet("color: #00A3E0; background-color: transparent;")
        header_layout.addWidget(subtitle)
        
        layout.addWidget(header_widget)
        
        # Instructions
        instructions = QLabel("Select an option to begin:")
        instructions.setAlignment(Qt.AlignmentFlag.AlignCenter)
        instructions_font = QFont()
        instructions_font.setPointSize(12)
        instructions_font.setBold(True)
        instructions.setFont(instructions_font)
        layout.addWidget(instructions)
        
        layout.addSpacing(20)
        
        # Navigation buttons (using global stylesheet colors)
        btn_layout = QVBoxLayout()
        btn_layout.setSpacing(20)
        
        self.stage1_btn = QPushButton("🎫  Create New Request (Stage 1)")
        self.stage1_btn.setMinimumHeight(80)
        self.stage1_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_font = QFont()
        btn_font.setPointSize(14)
        btn_font.setBold(True)
        self.stage1_btn.setFont(btn_font)
        btn_layout.addWidget(self.stage1_btn)
        
        self.stage2_btn = QPushButton("📋  Manage Contracts (Stage 2)")
        self.stage2_btn.setMinimumHeight(80)
        self.stage2_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.stage2_btn.setFont(btn_font)
        btn_layout.addWidget(self.stage2_btn)
        layout.addLayout(btn_layout)
        layout.addStretch()
        
        self.setLayout(layout)


class Stage1IntakeForm(QWidget):
    """Stage 1: Initial intake form"""
    
    def __init__(self, data_manager, parent=None):
        super().__init__(parent)
        self.data_manager = data_manager
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout()
        
        # Title
        title = QLabel("Stage 1: New Request Intake")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        # Form
        form_layout = QFormLayout()
        form_layout.setSpacing(15)
        
        self.subject_input = QLineEdit()
        self.subject_input.setPlaceholderText("Enter request subject")
        form_layout.addRow("Subject*:", self.subject_input)
        
        self.description_input = QTextEdit()
        self.description_input.setPlaceholderText("Detailed description of the request")
        self.description_input.setMaximumHeight(100)
        form_layout.addRow("Description*:", self.description_input)
        
        self.requestor_name_input = QLineEdit()
        form_layout.addRow("Requestor Name*:", self.requestor_name_input)
        
        self.requestor_email_input = QLineEdit()
        self.requestor_email_input.setPlaceholderText("email@example.com")
        form_layout.addRow("Requestor Email*:", self.requestor_email_input)
        
        self.department_input = QComboBox()
        self.department_input.addItems([
            "Select Department",
            "Finance",
            "Operations",
            "IT",
            "Human Resources",
            "Facilities",
            "Legal",
            "Procurement"
        ])
        form_layout.addRow("Department*:", self.department_input)
        
        self.procurement_type_input = QComboBox()
        self.procurement_type_input.addItems([
            "Select Type",
            "Goods",
            "Services",
            "Construction",
            "Consulting",
            "Maintenance"
        ])
        form_layout.addRow("Procurement Type*:", self.procurement_type_input)
        
        self.request_date_input = QDateEdit()
        self.request_date_input.setDate(QDate.currentDate())
        self.request_date_input.setCalendarPopup(True)
        form_layout.addRow("Request Date*:", self.request_date_input)
        
        self.triage_status_input = QComboBox()
        self.triage_status_input.addItems([
            "Pending Review",
            "Under Evaluation",
            "Approved for Processing",
            "Rejected",
            "On Hold"
        ])
        form_layout.addRow("Triage Status:", self.triage_status_input)
        
        layout.addLayout(form_layout)
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setMinimumWidth(100)
        btn_layout.addWidget(self.cancel_btn)
        
        self.submit_btn = QPushButton("Submit Request")
        self.submit_btn.setMinimumWidth(150)
        self.submit_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-weight: bold;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #388E3C;
            }
        """)
        self.submit_btn.clicked.connect(self._submit_request)
        btn_layout.addWidget(self.submit_btn)
        
        layout.addLayout(btn_layout)
        layout.addStretch()
        
        self.setLayout(layout)
    
    def _submit_request(self):
        """Validate and submit the request"""
        # Validation
        if not self.subject_input.text().strip():
            QMessageBox.warning(self, "Validation Error", "Subject is required")
            return
        
        if not self.description_input.toPlainText().strip():
            QMessageBox.warning(self, "Validation Error", "Description is required")
            return
        
        if not self.requestor_name_input.text().strip():
            QMessageBox.warning(self, "Validation Error", "Requestor Name is required")
            return
        
        if not self.requestor_email_input.text().strip():
            QMessageBox.warning(self, "Validation Error", "Requestor Email is required")
            return
        
        # Validate email format
        email = self.requestor_email_input.text().strip()
        if '@' not in email or '.' not in email.split('@')[-1]:
            QMessageBox.warning(
                self, 
                "Validation Error", 
                "Invalid email format. Please enter a valid email address (e.g., name@hospital.org)"
            )
            return  # Stay on form - don't proceed
        
        if self.department_input.currentText() == "Select Department":
            QMessageBox.warning(self, "Validation Error", "Please select a department")
            return
        
        if self.procurement_type_input.currentText() == "Select Type":
            QMessageBox.warning(self, "Validation Error", "Please select a procurement type")
            return
        
        # Create ticket data
        ticket_data = {
            "subject": self.subject_input.text().strip(),
            "description": self.description_input.toPlainText().strip(),
            "requestor_name": self.requestor_name_input.text().strip(),
            "requestor_email": self.requestor_email_input.text().strip(),
            "department": self.department_input.currentText(),
            "procurement_type": self.procurement_type_input.currentText(),
            "request_date": self.request_date_input.date().toString("yyyy-MM-dd"),
            "triage_status": self.triage_status_input.currentText()
        }
        
        # Save ticket
        ticket_id = self.data_manager.save_stage1_ticket(ticket_data)
        
        # Show success message
        QMessageBox.information(
            self,
            "Success",
            f"Request submitted successfully!\n\nTicket ID: {ticket_id}"
        )
        
        # Clear form
        self._clear_form()
    
    def _clear_form(self):
        """Clear all form fields"""
        self.subject_input.clear()
        self.description_input.clear()
        self.requestor_name_input.clear()
        self.requestor_email_input.clear()
        self.department_input.setCurrentIndex(0)
        self.procurement_type_input.setCurrentIndex(0)
        self.request_date_input.setDate(QDate.currentDate())
        self.triage_status_input.setCurrentIndex(0)


class Stage2Selection(QWidget):
    """Stage 2: Workflow and ticket selection"""
    
    def __init__(self, data_manager, parent=None):
        super().__init__(parent)
        self.data_manager = data_manager
        self.selected_workflow = None
        self.selected_ticket_id = None
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout()
        
        # Title
        title = QLabel("Stage 2: Contract Management")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        layout.addSpacing(20)
        
        # Step 1: Workflow Selection
        workflow_group = QGroupBox("Step 1: Select Workflow Type")
        workflow_layout = QVBoxLayout()
        
        self.workflow_group_btns = QButtonGroup()
        
        self.capital_radio = QRadioButton("Capital, Construction & Services (C-C-S)")
        self.workflow_group_btns.addButton(self.capital_radio)
        workflow_layout.addWidget(self.capital_radio)
        
        self.consumables_radio = QRadioButton("Consumables")
        self.workflow_group_btns.addButton(self.consumables_radio)
        workflow_layout.addWidget(self.consumables_radio)
        
        workflow_group.setLayout(workflow_layout)
        layout.addWidget(workflow_group)
        
        # Step 2: Ticket Selection
        ticket_group = QGroupBox("Step 2: Select Ticket ID")
        ticket_layout = QFormLayout()
        
        self.ticket_combo = QComboBox()
        self.ticket_combo.currentTextChanged.connect(self._on_ticket_selected)
        ticket_layout.addRow("Ticket ID:", self.ticket_combo)
        
        self.ticket_info_label = QLabel("")
        self.ticket_info_label.setWordWrap(True)
        self.ticket_info_label.setStyleSheet("color: #666; font-style: italic;")
        ticket_layout.addRow("", self.ticket_info_label)
        
        ticket_group.setLayout(ticket_layout)
        layout.addWidget(ticket_group)
        
        # Step 3: Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.back_btn = QPushButton("← Back to Home")
        self.back_btn.setMinimumWidth(150)
        btn_layout.addWidget(self.back_btn)
        
        self.proceed_btn = QPushButton("Proceed →")
        self.proceed_btn.setMinimumWidth(150)
        self.proceed_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-weight: bold;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #388E3C;
            }
        """)
        self.proceed_btn.setEnabled(False)
        btn_layout.addWidget(self.proceed_btn)
        
        layout.addLayout(btn_layout)
        layout.addStretch()
        
        self.setLayout(layout)
        
        # Connect signals
        self.workflow_group_btns.buttonClicked.connect(self._on_workflow_selected)
    
    def showEvent(self, event):
        """Refresh ticket list when shown"""
        super().showEvent(event)
        self._refresh_tickets()
    
    def _refresh_tickets(self):
        """Refresh the ticket dropdown"""
        self.ticket_combo.clear()
        self.ticket_combo.addItem("Select a ticket...")
        
        tickets = self.data_manager.get_stage1_tickets()
        for ticket in tickets:
            self.ticket_combo.addItem(f"{ticket['ticket_id']} - {ticket['subject']}")
    
    def _on_workflow_selected(self):
        """Handle workflow selection"""
        if self.capital_radio.isChecked():
            self.selected_workflow = "Capital"
        elif self.consumables_radio.isChecked():
            self.selected_workflow = "Consumables"
        
        self._update_proceed_button()
    
    def _on_ticket_selected(self, text):
        """Handle ticket selection"""
        if text and text != "Select a ticket...":
            self.selected_ticket_id = text.split(" - ")[0]
            
            # Display ticket info
            ticket = self.data_manager.get_ticket_by_id(self.selected_ticket_id)
            if ticket:
                info_text = f"Requestor: {ticket['requestor_name']} | Department: {ticket['department']} | Type: {ticket['procurement_type']}"
                self.ticket_info_label.setText(info_text)
        else:
            self.selected_ticket_id = None
            self.ticket_info_label.setText("")
        
        self._update_proceed_button()
    
    def _update_proceed_button(self):
        """Enable proceed button if both selections are made"""
        self.proceed_btn.setEnabled(
            self.selected_workflow is not None and 
            self.selected_ticket_id is not None
        )


class Stage2CCSForm(QWidget):
    """Stage 2: Capital, Construction & Services form with sub-stage workflow"""
    
    def __init__(self, data_manager, parent=None):
        super().__init__(parent)
        self.data_manager = data_manager
        self.ticket_id = None
        self.ticket_data = None
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout()
        
        # Title
        title = QLabel("Capital, Construction & Services Contract")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        # Status Widget
        self.status_widget = StatusWidget()
        self.status_widget.connect_status_changed(self._on_status_changed)
        layout.addWidget(self.status_widget)
        
        layout.addSpacing(10)
        
        # Scrollable form area
        form_widget = QWidget()
        form_layout = QVBoxLayout()
        
        # Section 1: Ticket Data (Read-Only)
        ticket_group = QGroupBox("Ticket Information (From Stage 1)")
        ticket_layout = QFormLayout()
        
        self.ticket_id_label = QLabel()
        ticket_layout.addRow("Ticket ID:", self.ticket_id_label)
        
        self.subject_label = QLabel()
        self.subject_label.setWordWrap(True)
        ticket_layout.addRow("Subject:", self.subject_label)
        
        self.requestor_label = QLabel()
        ticket_layout.addRow("Requestor:", self.requestor_label)
        
        self.department_label = QLabel()
        ticket_layout.addRow("Department:", self.department_label)
        
        ticket_group.setLayout(ticket_layout)
        form_layout.addWidget(ticket_group)
        
        # Section 2: Project Details (Drafting)
        self.project_group = QGroupBox("Project Details")
        project_layout = QFormLayout()
        
        self.contract_start_input = QDateEdit()
        self.contract_start_input.setDate(QDate.currentDate())
        self.contract_start_input.setCalendarPopup(True)
        project_layout.addRow("Contract Start Date:", self.contract_start_input)
        
        self.est_start_input = QDateEdit()
        self.est_start_input.setDate(QDate.currentDate())
        self.est_start_input.setCalendarPopup(True)
        project_layout.addRow("Estimated Start:", self.est_start_input)
        
        self.est_completion_input = QDateEdit()
        self.est_completion_input.setDate(QDate.currentDate().addMonths(6))
        self.est_completion_input.setCalendarPopup(True)
        project_layout.addRow("Estimated Completion:", self.est_completion_input)
        
        self.capital_budget_input = QDoubleSpinBox()
        self.capital_budget_input.setRange(0, 999999999)
        self.capital_budget_input.setPrefix("$ ")
        self.capital_budget_input.valueChanged.connect(self._calculate_total_budget)
        project_layout.addRow("Capital Budget:", self.capital_budget_input)
        
        self.operating_budget_input = QDoubleSpinBox()
        self.operating_budget_input.setRange(0, 999999999)
        self.operating_budget_input.setPrefix("$ ")
        self.operating_budget_input.valueChanged.connect(self._calculate_total_budget)
        project_layout.addRow("Operating Budget:", self.operating_budget_input)
        
        self.total_budget_label = QLabel("$ 0.00")
        self.total_budget_label.setStyleSheet("font-weight: bold; color: #2196F3;")
        project_layout.addRow("Total Budget:", self.total_budget_label)
        
        self.sourcing_strategy_input = QComboBox()
        self.sourcing_strategy_input.addItems([
            "Select Strategy",
            "Competitive Bid",
            "Single Source",
            "Sole Source",
            "Emergency Procurement",
            "Cooperative Purchasing"
        ])
        project_layout.addRow("Sourcing Strategy:", self.sourcing_strategy_input)
        
        self.category_input = QComboBox()
        self.category_input.addItems([
            "Select Category",
            "Construction",
            "Professional Services",
            "Equipment",
            "Technology",
            "Consulting"
        ])
        project_layout.addRow("Category:", self.category_input)
        
        self.subcategory_input = QComboBox()
        self.subcategory_input.addItems([
            "Select Sub-Category",
            "Building Construction",
            "Infrastructure",
            "Renovation",
            "Design Services",
            "Project Management"
        ])
        project_layout.addRow("Sub-Category:", self.subcategory_input)
        
        self.project_group.setLayout(project_layout)
        form_layout.addWidget(self.project_group)
        
        # Section 3: Legal & Execution (Negotiating)
        self.legal_group = QGroupBox("Legal & Vendor Execution")
        legal_layout = QFormLayout()
        
        self.legal_status_input = QComboBox()
        self.legal_status_input.addItems([
            "Not Started",
            "Under Review",
            "Approved",
            "Requires Revision",
            "Rejected"
        ])
        legal_layout.addRow("Legal Status:", self.legal_status_input)
        
        self.bobi_checkbox = QCheckBox("Meets BOBI Criteria")
        legal_layout.addRow("BOBI Criteria:", self.bobi_checkbox)
        
        self.contract_comments_input = QTextEdit()
        self.contract_comments_input.setMaximumHeight(80)
        self.contract_comments_input.setPlaceholderText("Enter any contract notes or comments...")
        legal_layout.addRow("Contract Comments:", self.contract_comments_input)
        
        self.vendor_name_input = QComboBox()
        self.vendor_name_input.addItems([
            "Select Vendor",
            "ABC Construction Inc.",
            "XYZ Engineering Services",
            "BuildRight Contractors",
            "ProServe Solutions",
            "Elite Project Management"
        ])
        self.vendor_name_input.currentTextChanged.connect(self._on_vendor_selected)
        legal_layout.addRow("Vendor Name:", self.vendor_name_input)
        
        self.vendor_id_label = QLabel("-")
        self.vendor_id_label.setStyleSheet("color: #666;")
        legal_layout.addRow("Vendor ID:", self.vendor_id_label)
        
        self.legal_group.setLayout(legal_layout)
        form_layout.addWidget(self.legal_group)
        
        form_widget.setLayout(form_layout)
        layout.addWidget(form_widget)
        
        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.back_btn = QPushButton("← Back")
        self.back_btn.setMinimumWidth(100)
        btn_layout.addWidget(self.back_btn)
        
        self.save_btn = QPushButton("Save Progress")
        self.save_btn.setMinimumWidth(120)
        self.save_btn.clicked.connect(self._save_progress)
        btn_layout.addWidget(self.save_btn)
        
        self.complete_btn = QPushButton("Complete & Export")
        self.complete_btn.setMinimumWidth(150)
        self.complete_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-weight: bold;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #388E3C;
            }
        """)
        self.complete_btn.clicked.connect(self._complete_contract)
        btn_layout.addWidget(self.complete_btn)
        
        layout.addLayout(btn_layout)
        
        self.setLayout(layout)
    
    def load_ticket(self, ticket_id):
        """Load ticket data and existing Stage 2 record if available"""
        self.ticket_id = ticket_id
        self.ticket_data = self.data_manager.get_ticket_by_id(ticket_id)
        
        if not self.ticket_data:
            QMessageBox.warning(self, "Error", "Ticket not found")
            return
        
        # Populate ticket info
        self.ticket_id_label.setText(ticket_id)
        self.subject_label.setText(self.ticket_data['subject'])
        self.requestor_label.setText(f"{self.ticket_data['requestor_name']} ({self.ticket_data['requestor_email']})")
        self.department_label.setText(self.ticket_data['department'])
        
        # Check for existing Stage 2 record
        existing_record = self.data_manager.get_stage2_record("Capital", ticket_id)
        
        if existing_record:
            # Load existing data
            self._load_existing_data(existing_record)
        else:
            # Start fresh in Drafting mode
            self.status_widget.set_status("Drafting")
            self._on_status_changed("Drafting")
    
    def _load_existing_data(self, record):
        """Load existing Stage 2 record data"""
        # Set status
        status = record.get('status', 'Drafting')
        self.status_widget.set_status(status)
        
        # Load project details
        if 'contract_start' in record:
            self.contract_start_input.setDate(QDate.fromString(record['contract_start'], "yyyy-MM-dd"))
        if 'est_start' in record:
            self.est_start_input.setDate(QDate.fromString(record['est_start'], "yyyy-MM-dd"))
        if 'est_completion' in record:
            self.est_completion_input.setDate(QDate.fromString(record['est_completion'], "yyyy-MM-dd"))
        
        self.capital_budget_input.setValue(record.get('capital_budget', 0))
        self.operating_budget_input.setValue(record.get('operating_budget', 0))
        
        if 'sourcing_strategy' in record:
            index = self.sourcing_strategy_input.findText(record['sourcing_strategy'])
            if index >= 0:
                self.sourcing_strategy_input.setCurrentIndex(index)
        
        if 'category' in record:
            index = self.category_input.findText(record['category'])
            if index >= 0:
                self.category_input.setCurrentIndex(index)
        
        if 'subcategory' in record:
            index = self.subcategory_input.findText(record['subcategory'])
            if index >= 0:
                self.subcategory_input.setCurrentIndex(index)
        
        # Load legal details
        if 'legal_status' in record:
            index = self.legal_status_input.findText(record['legal_status'])
            if index >= 0:
                self.legal_status_input.setCurrentIndex(index)
        
        self.bobi_checkbox.setChecked(record.get('bobi_criteria', False))
        self.contract_comments_input.setPlainText(record.get('contract_comments', ''))
        
        if 'vendor_name' in record:
            index = self.vendor_name_input.findText(record['vendor_name'])
            if index >= 0:
                self.vendor_name_input.setCurrentIndex(index)
        
        # Update UI based on status
        self._on_status_changed(status)
    
    def _on_status_changed(self, new_status):
        """Handle status changes and update UI accordingly"""
        if new_status == "Drafting":
            # Enable project details, disable legal
            self._set_group_enabled(self.project_group, True)
            self._set_group_enabled(self.legal_group, False)
            self.save_btn.setEnabled(True)
            self.complete_btn.setEnabled(False)
        
        elif new_status == "Negotiating":
            # Keep project details enabled, enable legal
            self._set_group_enabled(self.project_group, True)
            self._set_group_enabled(self.legal_group, True)
            self.save_btn.setEnabled(True)
            self.complete_btn.setEnabled(True)
        
        elif new_status == "Completed":
            # Lock everything to read-only
            self._set_group_enabled(self.project_group, False)
            self._set_group_enabled(self.legal_group, False)
            self.save_btn.setEnabled(False)
            self.complete_btn.setEnabled(False)
            
            # Show completion message
            QMessageBox.information(
                self,
                "Contract Completed",
                "This contract has been marked as Completed.\n\n"
                "All fields are now read-only.\n\n"
                "NOTE: In production, this would trigger export to SharePoint."
            )
    
    def _set_group_enabled(self, group_box, enabled):
        """Enable or disable all widgets in a group box"""
        for child in group_box.findChildren(QWidget):
            if not isinstance(child, QLabel):
                child.setEnabled(enabled)
    
    def _calculate_total_budget(self):
        """Calculate and display total budget"""
        total = self.capital_budget_input.value() + self.operating_budget_input.value()
        self.total_budget_label.setText(f"$ {total:,.2f}")
    
    def _on_vendor_selected(self, vendor_name):
        """Auto-fill vendor ID when vendor is selected"""
        vendor_ids = {
            "ABC Construction Inc.": "VEN-1001",
            "XYZ Engineering Services": "VEN-1002",
            "BuildRight Contractors": "VEN-1003",
            "ProServe Solutions": "VEN-1004",
            "Elite Project Management": "VEN-1005"
        }
        
        vendor_id = vendor_ids.get(vendor_name, "-")
        self.vendor_id_label.setText(vendor_id)
    
    def _save_progress(self):
        """Save current progress without completing"""
        record_data = self._collect_form_data()
        
        if self.data_manager.save_stage2_record("Capital", record_data):
            QMessageBox.information(self, "Success", "Progress saved successfully!")
        else:
            QMessageBox.warning(self, "Error", "Failed to save progress")
    
    def _complete_contract(self):
        """Complete and finalize the contract"""
        # Validation
        if self.vendor_name_input.currentText() == "Select Vendor":
            QMessageBox.warning(self, "Validation Error", "Please select a vendor before completing")
            return
        
        if self.legal_status_input.currentText() not in ["Approved"]:
            reply = QMessageBox.question(
                self,
                "Confirm Completion",
                "Legal status is not 'Approved'. Are you sure you want to complete?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.No:
                return
        
        # Save and mark as completed
        record_data = self._collect_form_data()
        record_data['status'] = 'Completed'
        record_data['completed_date'] = datetime.now().isoformat()
        
        if self.data_manager.save_stage2_record("Capital", record_data):
            # Update status widget
            self.status_widget.set_status("Completed")
            
            # NOTE: In production, this would trigger SharePoint export
            # sharepoint_api.export_contract(record_data)
            
            QMessageBox.information(
                self,
                "Contract Completed",
                f"Contract {self.ticket_id} has been completed!\n\n"
                "NOTE: In production, this would export to SharePoint."
            )
        else:
            QMessageBox.warning(self, "Error", "Failed to complete contract")
    
    def _collect_form_data(self):
        """Collect all form data into a dictionary"""
        return {
            'ticket_id': self.ticket_id,
            'workflow_type': 'Capital',
            'status': self.status_widget.get_status(),
            'contract_start': self.contract_start_input.date().toString("yyyy-MM-dd"),
            'est_start': self.est_start_input.date().toString("yyyy-MM-dd"),
            'est_completion': self.est_completion_input.date().toString("yyyy-MM-dd"),
            'capital_budget': self.capital_budget_input.value(),
            'operating_budget': self.operating_budget_input.value(),
            'total_budget': self.capital_budget_input.value() + self.operating_budget_input.value(),
            'sourcing_strategy': self.sourcing_strategy_input.currentText(),
            'category': self.category_input.currentText(),
            'subcategory': self.subcategory_input.currentText(),
            'legal_status': self.legal_status_input.currentText(),
            'bobi_criteria': self.bobi_checkbox.isChecked(),
            'contract_comments': self.contract_comments_input.toPlainText(),
            'vendor_name': self.vendor_name_input.currentText(),
            'vendor_id': self.vendor_id_label.text(),
            'last_updated': datetime.now().isoformat()
        }


class Stage2ConsumablesForm(QWidget):
    """Stage 2: Consumables form with triage logic and sub-stage workflow"""
    
    def __init__(self, data_manager, parent=None):
        super().__init__(parent)
        self.data_manager = data_manager
        self.ticket_id = None
        self.ticket_data = None
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout()
        
        # Title
        title = QLabel("Consumables Contract")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        # Status Widget
        self.status_widget = StatusWidget()
        self.status_widget.connect_status_changed(self._on_status_changed)
        layout.addWidget(self.status_widget)
        
        layout.addSpacing(10)
        
        # Form content
        form_widget = QWidget()
        form_layout = QVBoxLayout()
        
        # Ticket Information
        ticket_group = QGroupBox("Ticket Information (From Stage 1)")
        ticket_layout = QFormLayout()
        
        self.ticket_id_label = QLabel()
        ticket_layout.addRow("Ticket ID:", self.ticket_id_label)
        
        self.subject_label = QLabel()
        self.subject_label.setWordWrap(True)
        ticket_layout.addRow("Subject:", self.subject_label)
        
        self.requestor_label = QLabel()
        ticket_layout.addRow("Requestor:", self.requestor_label)
        
        self.department_label = QLabel()
        ticket_layout.addRow("Department:", self.department_label)
        
        ticket_group.setLayout(ticket_layout)
        form_layout.addWidget(ticket_group)
        
        # Triage Selection
        self.triage_group = QGroupBox("Triage Selection")
        triage_layout = QVBoxLayout()
        
        self.triage_button_group = QButtonGroup()
        
        self.mmc_radio = QRadioButton("MMC (Materials Management Consumables)")
        self.triage_button_group.addButton(self.mmc_radio)
        self.mmc_radio.toggled.connect(self._on_triage_changed)
        triage_layout.addWidget(self.mmc_radio)
        
        self.hpro_radio = QRadioButton("HPRO (Healthcare Procurement)")
        self.triage_button_group.addButton(self.hpro_radio)
        self.hpro_radio.toggled.connect(self._on_triage_changed)
        triage_layout.addWidget(self.hpro_radio)
        
        self.local_radio = QRadioButton("LOCAL (Local Procurement)")
        self.triage_button_group.addButton(self.local_radio)
        self.local_radio.toggled.connect(self._on_triage_changed)
        triage_layout.addWidget(self.local_radio)
        
        self.triage_group.setLayout(triage_layout)
        form_layout.addWidget(self.triage_group)
        
        # MMC Fields
        self.mmc_group = QGroupBox("MMC Details")
        mmc_layout = QFormLayout()
        
        self.sdr_spend_input = QDoubleSpinBox()
        self.sdr_spend_input.setRange(0, 999999999)
        self.sdr_spend_input.setPrefix("$ ")
        mmc_layout.addRow("SDR Spend Report:", self.sdr_spend_input)
        
        self.item_count_input = QSpinBox()
        self.item_count_input.setRange(0, 999999)
        mmc_layout.addRow("Item Count:", self.item_count_input)
        
        self.mmc_group.setLayout(mmc_layout)
        self.mmc_group.setVisible(False)
        form_layout.addWidget(self.mmc_group)
        
        # HPRO Fields
        self.hpro_group = QGroupBox("HPRO Details")
        hpro_layout = QFormLayout()
        
        self.commitment_survey_input = QLineEdit()
        self.commitment_survey_input.setPlaceholderText("Enter commitment survey details")
        hpro_layout.addRow("Commitment Survey:", self.commitment_survey_input)
        
        self.hospital_spend_input = QDoubleSpinBox()
        self.hospital_spend_input.setRange(0, 999999999)
        self.hospital_spend_input.setPrefix("$ ")
        hpro_layout.addRow("Hospital Spend Review:", self.hospital_spend_input)
        
        self.hpro_group.setLayout(hpro_layout)
        self.hpro_group.setVisible(False)
        form_layout.addWidget(self.hpro_group)
        
        # LOCAL Fields
        self.local_group = QGroupBox("LOCAL Details")
        local_layout = QFormLayout()
        
        self.rfx_description_input = QTextEdit()
        self.rfx_description_input.setMaximumHeight(80)
        self.rfx_description_input.setPlaceholderText("Describe the RFX process...")
        local_layout.addRow("RFX Description:", self.rfx_description_input)
        
        self.program_input = QComboBox()
        self.program_input.addItems([
            "Select Program",
            "Emergency Services",
            "Patient Care",
            "Administrative",
            "Facility Maintenance",
            "IT Services"
        ])
        local_layout.addRow("Program:", self.program_input)
        
        self.local_group.setLayout(local_layout)
        self.local_group.setVisible(False)
        form_layout.addWidget(self.local_group)
        
        # Completion Details (Negotiating phase)
        self.completion_group = QGroupBox("Completion Details")
        completion_layout = QFormLayout()
        
        self.awarded_vendor_input = QComboBox()
        self.awarded_vendor_input.addItems([
            "Select Vendor",
            "MedSupply Corp",
            "Healthcare Partners Inc",
            "ProMed Solutions",
            "CareSource Distributors",
            "MedEquip Plus"
        ])
        self.awarded_vendor_input.currentTextChanged.connect(self._on_vendor_selected)
        completion_layout.addRow("Awarded Vendor:", self.awarded_vendor_input)
        
        self.vendor_id_label = QLabel("-")
        self.vendor_id_label.setStyleSheet("color: #666;")
        completion_layout.addRow("Vendor ID:", self.vendor_id_label)
        
        self.distributor_input = QLineEdit()
        self.distributor_input.setPlaceholderText("Enter distributor name")
        completion_layout.addRow("Distributor Name:", self.distributor_input)
        
        self.completion_group.setLayout(completion_layout)
        form_layout.addWidget(self.completion_group)
        
        form_widget.setLayout(form_layout)
        layout.addWidget(form_widget)
        
        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.back_btn = QPushButton("← Back")
        self.back_btn.setMinimumWidth(100)
        btn_layout.addWidget(self.back_btn)
        
        self.save_btn = QPushButton("Save Progress")
        self.save_btn.setMinimumWidth(120)
        self.save_btn.clicked.connect(self._save_progress)
        btn_layout.addWidget(self.save_btn)
        
        self.complete_btn = QPushButton("Complete & Export")
        self.complete_btn.setMinimumWidth(150)
        self.complete_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-weight: bold;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #388E3C;
            }
        """)
        self.complete_btn.clicked.connect(self._complete_contract)
        btn_layout.addWidget(self.complete_btn)
        
        layout.addLayout(btn_layout)
        
        self.setLayout(layout)
    
    def load_ticket(self, ticket_id):
        """Load ticket data and existing Stage 2 record if available"""
        self.ticket_id = ticket_id
        self.ticket_data = self.data_manager.get_ticket_by_id(ticket_id)
        
        if not self.ticket_data:
            QMessageBox.warning(self, "Error", "Ticket not found")
            return
        
        # Populate ticket info
        self.ticket_id_label.setText(ticket_id)
        self.subject_label.setText(self.ticket_data['subject'])
        self.requestor_label.setText(f"{self.ticket_data['requestor_name']} ({self.ticket_data['requestor_email']})")
        self.department_label.setText(self.ticket_data['department'])
        
        # Check for existing Stage 2 record
        existing_record = self.data_manager.get_stage2_record("Consumables", ticket_id)
        
        if existing_record:
            self._load_existing_data(existing_record)
        else:
            self.status_widget.set_status("Drafting")
            self._on_status_changed("Drafting")
    
    def _load_existing_data(self, record):
        """Load existing Stage 2 record data"""
        status = record.get('status', 'Drafting')
        self.status_widget.set_status(status)
        
        # Load triage selection
        triage_type = record.get('triage_type')
        if triage_type == 'MMC':
            self.mmc_radio.setChecked(True)
            self.sdr_spend_input.setValue(record.get('sdr_spend', 0))
            self.item_count_input.setValue(record.get('item_count', 0))
        elif triage_type == 'HPRO':
            self.hpro_radio.setChecked(True)
            self.commitment_survey_input.setText(record.get('commitment_survey', ''))
            self.hospital_spend_input.setValue(record.get('hospital_spend', 0))
        elif triage_type == 'LOCAL':
            self.local_radio.setChecked(True)
            self.rfx_description_input.setPlainText(record.get('rfx_description', ''))
            if 'program' in record:
                index = self.program_input.findText(record['program'])
                if index >= 0:
                    self.program_input.setCurrentIndex(index)
        
        # Load completion details
        if 'awarded_vendor' in record:
            index = self.awarded_vendor_input.findText(record['awarded_vendor'])
            if index >= 0:
                self.awarded_vendor_input.setCurrentIndex(index)
        
        self.distributor_input.setText(record.get('distributor_name', ''))
        
        self._on_status_changed(status)
    
    def _on_triage_changed(self):
        """Show/hide fields based on triage selection"""
        self.mmc_group.setVisible(self.mmc_radio.isChecked())
        self.hpro_group.setVisible(self.hpro_radio.isChecked())
        self.local_group.setVisible(self.local_radio.isChecked())
    
    def _on_status_changed(self, new_status):
        """Handle status changes"""
        if new_status == "Drafting":
            self._set_group_enabled(self.triage_group, True)
            self._set_group_enabled(self.mmc_group, True)
            self._set_group_enabled(self.hpro_group, True)
            self._set_group_enabled(self.local_group, True)
            self._set_group_enabled(self.completion_group, False)
            self.save_btn.setEnabled(True)
            self.complete_btn.setEnabled(False)
        
        elif new_status == "Negotiating":
            self._set_group_enabled(self.triage_group, True)
            self._set_group_enabled(self.mmc_group, True)
            self._set_group_enabled(self.hpro_group, True)
            self._set_group_enabled(self.local_group, True)
            self._set_group_enabled(self.completion_group, True)
            self.save_btn.setEnabled(True)
            self.complete_btn.setEnabled(True)
        
        elif new_status == "Completed":
            self._set_group_enabled(self.triage_group, False)
            self._set_group_enabled(self.mmc_group, False)
            self._set_group_enabled(self.hpro_group, False)
            self._set_group_enabled(self.local_group, False)
            self._set_group_enabled(self.completion_group, False)
            self.save_btn.setEnabled(False)
            self.complete_btn.setEnabled(False)
            
            QMessageBox.information(
                self,
                "Contract Completed",
                "This consumables contract has been marked as Completed.\n\n"
                "All fields are now read-only.\n\n"
                "NOTE: In production, this would trigger export to SharePoint."
            )
    
    def _set_group_enabled(self, group_box, enabled):
        """Enable or disable all widgets in a group box"""
        for child in group_box.findChildren(QWidget):
            if not isinstance(child, QLabel):
                child.setEnabled(enabled)
    
    def _on_vendor_selected(self, vendor_name):
        """Auto-fill vendor ID"""
        vendor_ids = {
            "MedSupply Corp": "VEN-2001",
            "Healthcare Partners Inc": "VEN-2002",
            "ProMed Solutions": "VEN-2003",
            "CareSource Distributors": "VEN-2004",
            "MedEquip Plus": "VEN-2005"
        }
        
        vendor_id = vendor_ids.get(vendor_name, "-")
        self.vendor_id_label.setText(vendor_id)
    
    def _save_progress(self):
        """Save current progress"""
        if not self._validate_triage_selection():
            return
        
        record_data = self._collect_form_data()
        
        if self.data_manager.save_stage2_record("Consumables", record_data):
            QMessageBox.information(self, "Success", "Progress saved successfully!")
        else:
            QMessageBox.warning(self, "Error", "Failed to save progress")
    
    def _complete_contract(self):
        """Complete the consumables contract"""
        if not self._validate_completion():
            return
        
        record_data = self._collect_form_data()
        record_data['status'] = 'Completed'
        record_data['completed_date'] = datetime.now().isoformat()
        
        if self.data_manager.save_stage2_record("Consumables", record_data):
            self.status_widget.set_status("Completed")
            
            # NOTE: In production, this would trigger SharePoint export
            # sharepoint_api.export_consumables_contract(record_data)
            
            QMessageBox.information(
                self,
                "Contract Completed",
                f"Consumables contract {self.ticket_id} has been completed!\n\n"
                "NOTE: In production, this would export to SharePoint."
            )
        else:
            QMessageBox.warning(self, "Error", "Failed to complete contract")
    
    def _validate_triage_selection(self):
        """Validate that a triage option is selected"""
        if not any([self.mmc_radio.isChecked(), self.hpro_radio.isChecked(), self.local_radio.isChecked()]):
            QMessageBox.warning(self, "Validation Error", "Please select a triage type (MMC, HPRO, or LOCAL)")
            return False
        return True
    
    def _validate_completion(self):
        """Validate completion requirements"""
        if not self._validate_triage_selection():
            return False
        
        if self.awarded_vendor_input.currentText() == "Select Vendor":
            QMessageBox.warning(self, "Validation Error", "Please select an awarded vendor")
            return False
        
        if not self.distributor_input.text().strip():
            QMessageBox.warning(self, "Validation Error", "Please enter a distributor name")
            return False
        
        # Validate triage-specific fields
        if self.mmc_radio.isChecked():
            if self.sdr_spend_input.value() == 0:
                QMessageBox.warning(self, "Validation Error", "Please enter SDR Spend Report value")
                return False
        elif self.hpro_radio.isChecked():
            if not self.commitment_survey_input.text().strip():
                QMessageBox.warning(self, "Validation Error", "Please enter commitment survey details")
                return False
        elif self.local_radio.isChecked():
            if not self.rfx_description_input.toPlainText().strip():
                QMessageBox.warning(self, "Validation Error", "Please enter RFX description")
                return False
            if self.program_input.currentText() == "Select Program":
                QMessageBox.warning(self, "Validation Error", "Please select a program")
                return False
        
        return True
    
    def _collect_form_data(self):
        """Collect all form data"""
        data = {
            'ticket_id': self.ticket_id,
            'workflow_type': 'Consumables',
            'status': self.status_widget.get_status(),
            'awarded_vendor': self.awarded_vendor_input.currentText(),
            'vendor_id': self.vendor_id_label.text(),
            'distributor_name': self.distributor_input.text().strip(),
            'last_updated': datetime.now().isoformat()
        }
        
        # Add triage-specific data
        if self.mmc_radio.isChecked():
            data['triage_type'] = 'MMC'
            data['sdr_spend'] = self.sdr_spend_input.value()
            data['item_count'] = self.item_count_input.value()
        elif self.hpro_radio.isChecked():
            data['triage_type'] = 'HPRO'
            data['commitment_survey'] = self.commitment_survey_input.text().strip()
            data['hospital_spend'] = self.hospital_spend_input.value()
        elif self.local_radio.isChecked():
            data['triage_type'] = 'LOCAL'
            data['rfx_description'] = self.rfx_description_input.toPlainText().strip()
            data['program'] = self.program_input.currentText()
        
        return data


class MainWindow(QMainWindow):
    """Main application window with navigation"""
    
    def __init__(self):
        super().__init__()
        self.data_manager = DataManager()
        self._init_ui()
    
    def _init_ui(self):
        self.setWindowTitle("Contract Management Solution")
        self.setGeometry(100, 100, 1200, 800)
        
        # Central widget with stacked layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout()
        central_widget.setLayout(layout)
        
        # Stacked widget for navigation
        self.stacked_widget = QStackedWidget()
        layout.addWidget(self.stacked_widget)
        
        # Create screens
        self.home_screen = HomeScreen()
        self.stage1_form = Stage1IntakeForm(self.data_manager)
        self.stage2_selection = Stage2Selection(self.data_manager)
        self.stage2_ccs_form = Stage2CCSForm(self.data_manager)
        self.stage2_consumables_form = Stage2ConsumablesForm(self.data_manager)
        
        # Add screens to stacked widget
        self.stacked_widget.addWidget(self.home_screen)
        self.stacked_widget.addWidget(self.stage1_form)
        self.stacked_widget.addWidget(self.stage2_selection)
        self.stacked_widget.addWidget(self.stage2_ccs_form)
        self.stacked_widget.addWidget(self.stage2_consumables_form)
        
        # Connect navigation signals
        self.home_screen.stage1_btn.clicked.connect(lambda: self.stacked_widget.setCurrentWidget(self.stage1_form))
        self.home_screen.stage2_btn.clicked.connect(lambda: self.stacked_widget.setCurrentWidget(self.stage2_selection))
        
        self.stage1_form.cancel_btn.clicked.connect(lambda: self.stacked_widget.setCurrentWidget(self.home_screen))
        self.stage1_form.submit_btn.clicked.connect(self._on_stage1_submit)
        
        self.stage2_selection.back_btn.clicked.connect(lambda: self.stacked_widget.setCurrentWidget(self.home_screen))
        self.stage2_selection.proceed_btn.clicked.connect(self._on_stage2_proceed)
        
        self.stage2_ccs_form.back_btn.clicked.connect(lambda: self.stacked_widget.setCurrentWidget(self.stage2_selection))
        self.stage2_consumables_form.back_btn.clicked.connect(lambda: self.stacked_widget.setCurrentWidget(self.stage2_selection))
        
        # Show home screen
        self.stacked_widget.setCurrentWidget(self.home_screen)
    
    def _on_stage1_submit(self):
        """Handle Stage 1 submission - return to home ONLY after successful submit"""
        # Check if form was cleared (indicates successful submission)
        # The form's _submit_ticket() clears fields only on success
        if not self.stage1_form.subject_input.text().strip():
            # Form was cleared = successful submission
            self.stacked_widget.setCurrentWidget(self.home_screen)
        # If form still has data = validation error occurred, stay on form
    
    def _on_stage2_proceed(self):
        """Navigate to appropriate Stage 2 form based on selection"""
        workflow = self.stage2_selection.selected_workflow
        ticket_id = self.stage2_selection.selected_ticket_id
        
        if workflow == "Capital":
            self.stage2_ccs_form.load_ticket(ticket_id)
            self.stacked_widget.setCurrentWidget(self.stage2_ccs_form)
        elif workflow == "Consumables":
            self.stage2_consumables_form.load_ticket(ticket_id)
            self.stacked_widget.setCurrentWidget(self.stage2_consumables_form)


def main():
    app = QApplication(sys.argv)
    
    # Set application-wide style
    app.setStyle('Fusion')
    
    # SickKids Color Scheme Branding
    # Primary: Dark Blue #003DA5
    # Secondary: Light Blue #00A3E0
    # Background: White #FFFFFF
    app.setStyleSheet("""
        /* Main Application */
        QMainWindow, QWidget {
            background-color: #FFFFFF;
            color: #003DA5;
            font-family: 'Segoe UI', Arial, sans-serif;
        }
        
        /* Buttons - SickKids Blue */
        QPushButton {
            background-color: #003DA5;
            color: white;
            border: none;
            border-radius: 5px;
            padding: 10px 20px;
            font-weight: bold;
            font-size: 11pt;
        }
        
        QPushButton:hover {
            background-color: #00A3E0;
        }
        
        QPushButton:pressed {
            background-color: #002D7A;
        }
        
        QPushButton:disabled {
            background-color: #CCCCCC;
            color: #666666;
        }
        
        /* Input Fields - Light Blue Borders */
        QLineEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit {
            background-color: white;
            border: 2px solid #00A3E0;
            border-radius: 4px;
            padding: 6px;
            color: #003DA5;
        }
        
        QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QDateEdit:focus {
            border: 2px solid #003DA5;
            background-color: #F0F8FF;
        }
        
        /* Dropdown Arrows - Dark Blue */
        QComboBox::drop-down, QDateEdit::drop-down {
            border: none;
            background-color: #003DA5;
            border-top-right-radius: 4px;
            border-bottom-right-radius: 4px;
            width: 20px;
        }
        
        QComboBox::down-arrow, QDateEdit::down-arrow {
            image: none;
            border-left: 4px solid transparent;
            border-right: 4px solid transparent;
            border-top: 6px solid white;
        }
        
        QComboBox QAbstractItemView {
            background-color: white;
            border: 2px solid #003DA5;
            selection-background-color: #00A3E0;
            selection-color: white;
        }
        
        /* Group Boxes - Light Blue Borders */
        QGroupBox {
            border: 2px solid #00A3E0;
            border-radius: 5px;
            margin-top: 10px;
            padding-top: 10px;
            font-weight: bold;
            color: #003DA5;
        }
        
        QGroupBox::title {
            subcontrol-origin: margin;
            subcontrol-position: top left;
            padding: 0 5px;
            background-color: white;
        }
        
        /* Radio Buttons */
        QRadioButton {
            color: #003DA5;
            spacing: 5px;
        }
        
        QRadioButton::indicator {
            width: 16px;
            height: 16px;
            border: 2px solid #00A3E0;
            border-radius: 9px;
            background-color: white;
        }
        
        QRadioButton::indicator:checked {
            background-color: #003DA5;
            border: 2px solid #003DA5;
        }
        
        /* Check Boxes */
        QCheckBox {
            color: #003DA5;
            spacing: 5px;
        }
        
        QCheckBox::indicator {
            width: 16px;
            height: 16px;
            border: 2px solid #00A3E0;
            border-radius: 3px;
            background-color: white;
        }
        
        QCheckBox::indicator:checked {
            background-color: #003DA5;
            border: 2px solid #003DA5;
        }
        
        /* Labels */
        QLabel {
            color: #003DA5;
            background-color: transparent;
        }
        
        /* Scroll Bars */
        QScrollBar:vertical {
            border: none;
            background-color: #F0F8FF;
            width: 12px;
        }
        
        QScrollBar::handle:vertical {
            background-color: #00A3E0;
            min-height: 20px;
            border-radius: 6px;
        }
        
        QScrollBar::handle:vertical:hover {
            background-color: #003DA5;
        }
        
        QScrollBar:horizontal {
            border: none;
            background-color: #F0F8FF;
            height: 12px;
        }
        
        QScrollBar::handle:horizontal {
            background-color: #00A3E0;
            min-width: 20px;
            border-radius: 6px;
        }
        
        QScrollBar::handle:horizontal:hover {
            background-color: #003DA5;
        }
        
        /* Message Boxes */
        QMessageBox {
            background-color: white;
        }
        
        QMessageBox QLabel {
            color: #003DA5;
        }
    """)
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == '__main__':
    main()