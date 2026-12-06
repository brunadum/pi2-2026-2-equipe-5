
import jwt

from django.conf import settings
from .models import Usuario


class JWTAuthenticationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.usuario = None

        authorization = request.headers.get("Authorization", "")
        partes = authorization.split()

        if len(partes) == 2 and partes[0].lower() == "bearer":
            token = partes[1]

            try:
                payload = jwt.decode(
                    token,
                    settings.SECRET_KEY,
                    algorithms=["HS256"]
                )

                id_usuario = payload.get("id_usuario")

                if type(id_usuario) is int:
                    request.usuario = Usuario.objects.select_related('perfil_acesso').filter(
                        pk=id_usuario,
                        ativo=True
                    ).first()

            except jwt.InvalidTokenError:
                pass

        return self.get_response(request)


# Rotas que respondem sem login: a própria tela de login e a documentação pública da API.
ROTAS_PUBLICAS = ('/api/login', '/api/docs', '/api/openapi.json')


class ExigirAutenticacaoMiddleware:
    """Nega por padrão: toda rota de /api/ exige usuário autenticado, exceto `ROTAS_PUBLICAS`.

    Roda em `process_view`, depois de todo o processamento de requisição, então enxerga o
    `request.usuario` definido por `JWTAuthenticationMiddleware`. Aqui só se verifica o login (401);
    perfil e permissões continuam em cada rota (`credito._acesso`). Uma rota nova já nasce protegida.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        caminho = request.path.rstrip('/')
        if request.method == 'OPTIONS' or not caminho.startswith('/api') or caminho in ROTAS_PUBLICAS:
            return None
        if isinstance(getattr(request, 'usuario', None), Usuario):
            return None
        from .views import _erro
        resposta = _erro('nao_autenticado', 'Autenticação necessária', 401)
        resposta['WWW-Authenticate'] = 'Bearer'
        return resposta
