"""Notificações push (chegam no celular mesmo com o app fechado).

Usa o padrão Web Push com chaves VAPID, geradas na primeira execução e guardadas em dados/vapid.pem.
Se a biblioteca pywebpush não estiver instalada, o app funciona igual, só sem push.
"""
import base64
import json
import os
import time
from pathlib import Path

try:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from pywebpush import WebPushException, webpush
    DISPONIVEL = True
except ImportError:  # pragma: no cover
    DISPONIVEL = False

_chave_publica = None


def _caminho():
    from .banco import CAMINHO
    return Path(CAMINHO).parent / "vapid.pem"


def iniciar() -> str | None:
    """Garante o par de chaves e devolve a chave pública (formato que o navegador espera)."""
    global _chave_publica
    if not DISPONIVEL:
        return None
    if _chave_publica:
        return _chave_publica
    arq = _caminho()
    if not arq.exists():
        arq.parent.mkdir(parents=True, exist_ok=True)
        privada = ec.generate_private_key(ec.SECP256R1())
        arq.write_bytes(privada.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                              serialization.NoEncryption()))
        os.chmod(arq, 0o600)
    privada = serialization.load_pem_private_key(arq.read_bytes(), password=None)
    bruto = privada.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    _chave_publica = base64.urlsafe_b64encode(bruto).rstrip(b"=").decode()
    return _chave_publica


def inscrever(c, usuario_id: int, inscricao: dict):
    if not inscricao.get("endpoint", "").startswith("https://"):
        raise ValueError("inscrição inválida")
    c.execute("INSERT OR REPLACE INTO push VALUES (?,?,?,?)",
              (inscricao["endpoint"], usuario_id, json.dumps(inscricao), time.time()))
    c.commit()


def enviar(c, usuario_id: int, titulo: str, corpo: str, url: str = "/?alertas=1") -> int:
    """Envia para todos os aparelhos do usuário. Devolve quantos receberam."""
    if not DISPONIVEL or not iniciar():
        return 0
    contato = os.environ.get("CONTATO_PUSH", "mailto:contato@example.com")
    enviados = 0
    for r in c.execute("SELECT endpoint, dados FROM push WHERE usuario_id=?", (usuario_id,)).fetchall():
        try:
            webpush(json.loads(r["dados"]), json.dumps({"titulo": titulo, "corpo": corpo, "url": url}),
                    vapid_private_key=str(_caminho()), vapid_claims={"sub": contato}, timeout=15)
            enviados += 1
        except WebPushException as e:
            if e.response is not None and e.response.status_code in (404, 410):  # aparelho desinscrito
                c.execute("DELETE FROM push WHERE endpoint=?", (r["endpoint"],))
                c.commit()
            else:
                print(f"push falhou: {e}", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"push falhou: {e}", flush=True)
    return enviados


def avisar_novos(c, novos: dict) -> None:
    """novos = {usuario_id: [imovel com 'filtro']} (saída de banco.gerar_alertas)."""
    brl = lambda v: f"R$ {v:,.0f}".replace(",", ".") if v else "preço a consultar"  # noqa: E731
    for usuario_id, itens in novos.items():
        i = itens[0]
        if len(itens) == 1:
            titulo = "Acabou de entrar um imóvel que você está buscando"
            corpo = f"{i.get('tipo')} em {i.get('cidade')}/{i.get('uf')}: {brl(i.get('preco'))} ({i['filtro']})"
            url = i.get("link") or "/?alertas=1"
        else:
            titulo = f"{len(itens)} imóveis novos nos seus alertas"
            corpo = f"{i.get('tipo')} em {i.get('cidade')}/{i.get('uf')}: {brl(i.get('preco'))} e mais {len(itens) - 1}"
            url = "/?alertas=1"
        enviar(c, usuario_id, titulo, corpo, url)
