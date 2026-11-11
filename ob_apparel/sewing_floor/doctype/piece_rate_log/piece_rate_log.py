import frappe
from frappe.model.document import Document
from frappe.utils import flt

class PieceRateLog(Document):
	def validate(self):
		self.gross_earnings = flt(flt(self.total_pieces) * flt(self.piece_rate), 2)
