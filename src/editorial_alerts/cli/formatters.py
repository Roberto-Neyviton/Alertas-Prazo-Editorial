import json

from pydantic import ValidationError

from editorial_alerts.core.article.schemas import ArticleSchemaOut
from editorial_alerts.core.editorial.schemas import EditorialSchemaOut
from editorial_alerts.core.prediction.schemas import PredictionTraceSchemaOut


def format_validation_error(exc: ValidationError) -> str:
    lines = ["Erro de validação nos dados informados:"]
    for error in exc.errors():
        loc = ".".join(str(part) for part in error.get("loc", ()))
        field_label = loc if loc else "entrada"
        lines.append(f"  - {field_label}: {error.get('msg', 'valor inválido')}")
    return "\n".join(lines)


def format_article(article: ArticleSchemaOut) -> str:
    deadline_str = article.deadline.isoformat() if article.deadline else "não definido"
    short_id = str(article.uuid)[:8]
    return (
        f"Matéria {article.uuid} [{short_id}] | título: {article.title} | "
        f"prazo: {deadline_str} | criada em: {article.created_at.isoformat()}"
    )


def format_update(update: EditorialSchemaOut) -> str:
    short_id = str(update.uuid)[:8]
    return (
        f"Atualização {update.uuid} [{short_id}] | matéria: {update.article_uuid} | "
        f"palavras: {update.remaining_word_count} | "
        f"horas até prazo: {update.hours_until_deadline} | "
        f"etapas: {update.remaining_editorial_steps} | "
        f"criada em: {update.created_at.isoformat()}"
    )


def format_prediction_outcome(trace: PredictionTraceSchemaOut) -> str:
    prediction = trace.prediction
    if prediction.status == "succeeded" and prediction.result:
        try:
            parsed = json.loads(prediction.result)
        except json.JSONDecodeError:
            return f"status=succeeded | resultado={prediction.result}"

        alert = parsed.get("alert")
        risk_score = parsed.get("risk_score")
        alert_label = "RISCO DE ATRASO" if alert else "NO PRAZO"
        risk_str = (
            f"{risk_score:.4f}"
            if isinstance(risk_score, float)
            else str(risk_score)
        )
        return (
            f"status=succeeded | alerta={alert_label} ({alert}) | "
            f"risco={risk_str}"
        )

    err = prediction.error_message or "erro desconhecido"
    return f"status={prediction.status} | erro={err}"


def format_trace(trace: PredictionTraceSchemaOut) -> str:
    pred = trace.prediction
    upd = trace.editorial_update
    art = trace.article
    outcome_str = format_prediction_outcome(trace)
    return (
        f"Predição {pred.uuid} ({pred.created_at.isoformat()}) | "
        f"origem={pred.origin} | modelo={pred.model_version}\n"
        f"  Matéria: {art.title} (uuid={art.uuid})\n"
        f"  Leitura ({upd.uuid}): palavras={upd.remaining_word_count}, "
        f"horas_ate_prazo={upd.hours_until_deadline}, "
        f"etapas={upd.remaining_editorial_steps}\n"
        f"  Resultado: {outcome_str}"
    )