import re
from urllib.parse import urlencode, parse_qsl

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.urls import reverse

from apps.agenda.models import AgendaEvent
from apps.cases.services.access import casos_visiveis_para
from apps.accounts.services.permissions import pode_editar_conteudo_juridico

from .forms import ClientForm
from .models import Client


CLOSED_CASE_STATUSES = (
    "Concluído",
    "Arquivado",
    "Cancelado",
)

CLIENTS_PER_PAGE = 10


def _is_ajax(request):
    """
    Identifica requisições realizadas pela interface via AJAX.
    """
    return (
        request.headers.get("x-requested-with")
        == "XMLHttpRequest"
    )


def _only_digits(value):
    """
    Retorna somente os dígitos de um valor.

    Exemplos:
    123.456.789-00 -> 12345678900
    (51) 99999-9922 -> 51999999922
    """
    return re.sub(r"\D", "", value or "")


def _render_client_form(
    request,
    form,
    *,
    client=None,
    status=200,
):
    """
    Renderiza o formulário de cliente.

    Requisições normais recebem a página completa.
    Requisições AJAX recebem somente o conteúdo necessário
    para o modal.
    """
    context = {
        "form": form,
        "client": client,
    }

    if _is_ajax(request):
        return render(
            request,
            "clients/_client_form.html",
            context,
            status=status,
        )

    return render(
        request,
        "clients/client_form.html",
        context,
        status=status,
    )


@login_required
def client_list(request):
    """
    Lista os clientes com busca no banco e paginação.

    A busca é realizada antes da paginação para garantir que
    todos os clientes cadastrados possam ser encontrados,
    independentemente da página em que estejam.

    CPF e telefone também podem ser pesquisados utilizando
    máscara, pois o termo informado é normalizado para dígitos.
    """
    search = request.GET.get("q", "").strip()

    clients_queryset = Client.objects.all()

    if search:
        search_digits = _only_digits(search)

        search_query = (
            Q(nome_completo__icontains=search)
            | Q(email__icontains=search)
            | Q(cpf__icontains=search)
            | Q(telefone__icontains=search)
        )

        if search_digits:
            search_query |= (
                Q(cpf__icontains=search_digits)
                | Q(telefone__icontains=search_digits)
            )

        clients_queryset = clients_queryset.filter(
            search_query
        )

    visible = casos_visiveis_para(request.user).order_by().values("pk")
    case_scope = Q(casos__pk__in=visible)
    clients_queryset = clients_queryset.annotate(
        case_count=Count("casos", filter=case_scope, distinct=True),
        active_count=Count("casos", filter=case_scope & ~Q(casos__status__nome__in=CLOSED_CASE_STATUSES), distinct=True),
    )
    no_contact = Q(telefone="", email="")
    # Indicators describe the searched portfolio, before the selected filter.
    metrics = {
        "total": clients_queryset.count(),
        "active": clients_queryset.filter(active_count__gt=0).count(),
        "empty": clients_queryset.filter(case_count=0).count(),
        "contact": clients_queryset.filter(no_contact).count(),
    }
    selected = request.GET.get("filter", "all")
    filters = {"all": Q(), "active": Q(active_count__gt=0),
               "empty": Q(case_count=0), "contact": no_contact}
    if selected not in filters:
        selected = "all"
    clients_queryset = clients_queryset.filter(filters[selected])
    sort = request.GET.get("sort", "az")
    orders = {"az": ("nome_completo", "pk"), "za": ("-nome_completo", "pk"),
              "recent": ("-criado_em", "pk"), "cases": ("-case_count", "nome_completo", "pk")}
    if sort not in orders:
        sort = "az"
    size = request.GET.get("size", "15")
    if size not in ("15", "30", "50"):
        size = "15"
    paginator = Paginator(clients_queryset.order_by(*orders[sort]), int(size))
    page_obj = paginator.get_page(request.GET.get("page"))
    from urllib.parse import urlencode
    params = {"q": search, "filter": selected, "sort": sort, "size": size}
    cards = []
    for key, label, hint, icon in (
        ("all", "Total de clientes", "Carteira cadastrada", "users"),
        ("active", "Com casos ativos", "Em acompanhamento", "briefcase"),
        ("empty", "Sem casos visíveis", "Sem vínculos acessíveis", "folder"),
        ("contact", "Sem contato", "Cadastro a complementar", "contact"),
    ):
        cards.append({"key": key, "label": label, "hint": hint, "icon": icon,
                      "count": metrics["total" if key == "all" else key],
                      "query": urlencode({**params, "filter": key})})
    return render(request, "clients/client_list.html", {
        "clients": page_obj.object_list, "page_obj": page_obj, "paginator": paginator,
        "search": search, "total_clients": paginator.count, "cards": cards,
        "selected": selected, "sort": sort, "size": size, "query": urlencode(params),
        "clear_query": urlencode({**params, "q": ""}),
        "page_header_text": "Carteira de clientes",
    })


@login_required
def client_create(request):
    if request.method == "POST":
        form = ClientForm(request.POST)

        if form.is_valid():
            client = form.save()

            if _is_ajax(request):
                return JsonResponse(
                    {
                        "success": True,
                        "client_id": client.pk,
                        "client_name": client.nome_completo,
                        "client_url": reverse("clients:detail", kwargs={"pk": client.pk}),
                        "message": (
                            "Cliente cadastrado com sucesso."
                        ),
                    }
                )

            return redirect(
                "clients:detail",
                pk=client.pk,
            )

        return _render_client_form(
            request,
            form,
            status=400,
        )

    form = ClientForm()

    return _render_client_form(
        request,
        form,
    )


@login_required
def client_update(request, pk):
    client = get_object_or_404(
        Client,
        pk=pk,
    )

    if request.method == "POST":
        form = ClientForm(
            request.POST,
            instance=client,
        )

        if form.is_valid():
            client = form.save()

            if _is_ajax(request):
                return JsonResponse(
                    {
                        "success": True,
                        "client_id": client.pk,
                        "client_name": client.nome_completo,
                        "client_url": reverse("clients:detail", kwargs={"pk": client.pk}),
                        "message": (
                            "Cliente atualizado com sucesso."
                        ),
                    }
                )

            return redirect(
                "clients:detail",
                pk=client.pk,
            )

        return _render_client_form(
            request,
            form,
            client=client,
            status=400,
        )

    form = ClientForm(
        instance=client,
    )

    return _render_client_form(
        request,
        form,
        client=client,
    )


@login_required
def client_detail(request, pk):
    client = get_object_or_404(Client, pk=pk)
    cases = casos_visiveis_para(request.user).filter(cliente=client).select_related("status")
    tab = request.GET.get("tab", "overview")
    if tab not in ("overview", "cases", "data"):
        tab = "overview"
    # Only carry portfolio query parameters, never a user-supplied destination.
    allowed = {"q", "filter", "sort", "size", "page"}
    back = urlencode([(k, v) for k, v in parse_qsl(request.GET.get("back", "")[:4000]) if k in allowed])
    base = {"back": back} if back else {}
    def link(**params):
        return "?" + urlencode({**base, **params})
    total = cases.count()
    active = cases.exclude(status__nome__in=CLOSED_CASE_STATUSES)
    active_count = active.count()
    context = {
        "cases": cases,
        "dossier_cases": cases,
        "client": client, "tab": tab, "total_cases": total,
        "active_cases_count": active_count, "closed_cases_count": total-active_count,
        "pode_criar_caso": pode_editar_conteudo_juridico(request.user),
        "page_header_text": "Ficha jurídica do cliente",
        "back_url": reverse("clients:list") + ("?" + back if back else ""),
        "back": back, "overview_url": link(tab="overview"),
        "cases_url": link(tab="cases"), "data_url": link(tab="data"),
        "active_url": link(tab="cases", state="active"),
        "closed_url": link(tab="cases", state="closed"),
    }
    if tab == "overview":
        context["recent_cases"] = active.order_by("-data_abertura", "-pk")[:3]
        context["next_event"] = AgendaEvent.objects.select_related("caso").filter(
            caso__in=cases.order_by().values("pk"), data__gte=timezone.localdate(),
            status__in=(AgendaEvent.Status.SCHEDULED, AgendaEvent.Status.CONFIRMED),
        ).order_by("data", "hora", "pk").first()
    elif tab == "cases":
        state = request.GET.get("state", "all")
        if state not in ("all", "active", "closed"):
            state = "all"
        search = request.GET.get("q", "").strip()[:200]
        sort = request.GET.get("sort", "recent")
        orders = {"recent": ("-data_abertura", "-pk"), "old": ("data_abertura", "pk"), "az": ("titulo", "pk")}
        if sort not in orders:
            sort = "recent"
        filtered = active if state == "active" else cases.filter(status__nome__in=CLOSED_CASE_STATUSES) if state == "closed" else cases
        if search:
            filtered = filtered.filter(Q(titulo__icontains=search) | Q(area_juridica__icontains=search) | Q(numero_processo__icontains=search) | Q(status__nome__icontains=search))
        page = Paginator(filtered.order_by(*orders[sort]), 10).get_page(request.GET.get("page"))
        context.update(case_page=page, cases=page.object_list, state=state, search=search, sort=sort,
                       case_query=urlencode({**base, "tab":"cases", "state":state, "q":search, "sort":sort}))
    return render(request, "clients/client_detail.html", context)
