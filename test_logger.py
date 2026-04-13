from core.logger import GatewayLogger

logger = GatewayLogger()

print("=== 整体统计 ===")
overall = logger.get_overall_stats()
print(overall)

print("\n=== 模板统计 ===")
template_stats = logger.get_template_stats()
print(template_stats)
