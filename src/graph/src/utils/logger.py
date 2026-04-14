import logging, json, sys

class GCPFormatter(logging.Formatter):
    def format(self, record):
        log_entry = {
            "severity": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
            "timestamp": self.formatTime(record),
            "trace": getattr(record, "trace", None)
        }
        return json.dumps(log_entry)

logging.basicConfig(stream=sys.stdout, level=logging.INFO)
for h in logging.getLogger().handlers:
    h.setFormatter(GCPFormatter())
    
    #Назначение: Структурированные логи для Google Cloud Logging (JSON-формат).