{{- define "ipg.pyEnv" -}}
- name: KAFKA_BOOTSTRAP
  value: redpanda:9092
- name: KAFKA_TOPIC
  value: payments.received
- name: INFERENCE_URL
  value: http://inference:8001
- name: CALLBACK_MAX_ATTEMPTS
  value: {{ .Values.callback.maxAttempts | quote }}
- name: CALLBACK_BACKOFF_BASE_SECONDS
  value: {{ .Values.callback.backoffBaseSeconds | quote }}
{{- end -}}
