import csv
from datetime import datetime

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login as auth_login, authenticate, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import get_user_model
from django.db.models import Max, Avg
from django.views.decorators.csrf import csrf_exempt
import json

from .forms import CategoriaForm
from .models import films, category, reviews, ranking


def cargar_peliculas(request):
    query = request.GET.get('q', '')

    if query:
        lista_peliculas = films.objects.filter(name__icontains=query)
    else:
        lista_peliculas = films.objects.all()

    for peli in lista_peliculas:
        media = reviews.objects.filter(filmscode=peli.code).aggregate(Avg('rating'))['rating__avg']
        peli.promedio_nota = round(media, 1) if media is not None else 0
        peli.estrellas_full = range(int(peli.promedio_nota))
        peli.estrellas_empty = range(5 - int(peli.promedio_nota))

    return render(request, 'inicio.html', {
        'peliculas': lista_peliculas,
        'query': query
    })


@login_required
def mostrar_inicio(request):
    return render(request, 'inicio.html')


@login_required
def cerrar_sesion(request):
    auth_logout(request)
    return redirect('login')


@login_required
def mostrar_inicio_admin(request):
    if request.user.role != 'admin':
        messages.error(request, "Acceso denegado: Solo para administradores.")
        return redirect('inicio')

    lista_peliculas = films.objects.all()

    for peli in lista_peliculas:
        media = reviews.objects.filter(filmscode=peli.code).aggregate(Avg('rating'))['rating__avg']
        peli.promedio_nota = round(media, 1) if media is not None else 0
        peli.estrellas_full = range(int(peli.promedio_nota))
        peli.estrellas_empty = range(5 - int(peli.promedio_nota))

    return render(request, 'admin_inicio.html', {'peliculas': lista_peliculas})


def mostrar_categorias(request):
    categorias = category.objects.all().order_by('name')
    form = CategoriaForm()
    return render(request, 'categorias.html', {
        'categorias': categorias,
        'form': form
    })


@staff_member_required
def crear_categorias(request):
    if request.method == "POST":
        form = CategoriaForm(request.POST)
        if form.is_valid():
            try:
                max_code = category.objects.aggregate(max_code=Max('code'))['max_code']
                next_code = (max_code or 0) + 1

                category.objects.create(
                    code=next_code,
                    name=form.cleaned_data['name'],
                    description=form.cleaned_data['description'],
                )
                messages.success(request, "Categoría creada correctamente.")
                return redirect('categorias')
            except Exception as e:
                messages.error(request, f"Error al guardar: {str(e)}")
        messages.error(request, "Corrige los errores en el formulario.")
    else:
        form = CategoriaForm()

    categorias = category.objects.all().order_by('name')
    return render(request, 'categorias.html', {
        'form': form,
        'categorias': categorias
    })


@staff_member_required
def editar_categoria(request, code):
    cat = get_object_or_404(category, code=code)

    nombre_antiguo = cat.name

    if request.method == "POST":
        form = CategoriaForm(request.POST, instance=cat)

        if form.is_valid():
            nuevo_nombre = form.cleaned_data['name']
            nueva_descripcion = form.cleaned_data['description']

            category.objects.filter(code=code).update(name=nuevo_nombre)
            category.objects.filter(code=code).update(description=nueva_descripcion)

            if nombre_antiguo != nuevo_nombre:
                todas_pelis = films.objects.all()

                for peli in todas_pelis:
                    if peli.categories and nombre_antiguo in peli.categories:
                        nueva_lista = [nuevo_nombre if c == nombre_antiguo else c for c in peli.categories]

                        films.objects.filter(code=peli.code).update(categories=nueva_lista)

            messages.success(request, "Categoría y películas asociadas actualizadas correctamente.")
            return redirect('categorias')
        messages.error(request, "Corrige los errores en el formulario.")
    else:
        form = CategoriaForm(instance=cat)

    categorias = category.objects.all().order_by('name')
    return render(request, 'categorias.html', {
        'form': form,
        'categorias': categorias,
        'edit_mode': True,
        'edit_code': code
    })


@staff_member_required
def eliminar_categoria(request, code):
    if request.method == "POST":
        cat = get_object_or_404(category, code=code)

        try:
            nombre_a_borrar = cat.name
            codigo_a_borrar = cat.code

            category.objects.filter(code=code).delete()

            rankings_borrados = ranking.objects.filter(categoryCode=codigo_a_borrar).delete()

            todas_pelis = films.objects.all()
            for peli in todas_pelis:
                if peli.categories and nombre_a_borrar in peli.categories:
                    nueva_lista = [c for c in peli.categories if c != nombre_a_borrar]
                    films.objects.filter(code=peli.code).update(categories=nueva_lista)

            messages.success(request, f"Categoría '{nombre_a_borrar}' eliminada. Se han borrado también sus rankings asociados.")

        except Exception as e:
            messages.error(request, f"No se pudo eliminar: {str(e)}")

    return redirect('categorias')


@staff_member_required
def relacionar_pelicula(request, code):
    cat = get_object_or_404(category, code=code)
    if request.method == "POST":
        pelicula_code = request.POST.get('pelicula_code')

        if pelicula_code:
            try:
                cod_peli = int(pelicula_code)
                peli_obj = films.objects.get(code=cod_peli)
                lista_categorias = peli_obj.categories if isinstance(peli_obj.categories, list) else []

                if cat.name in lista_categorias:
                    messages.warning(request, f"La película ya tiene la categoría '{cat.name}'.")
                else:
                    lista_categorias.append(cat.name)
                    films.objects.filter(code=cod_peli).update(categories=lista_categorias)

                    messages.success(request, f"Categoría '{cat.name}' añadida a '{peli_obj.name}'.")

            except films.DoesNotExist:
                messages.error(request, "La película no existe.")
            except Exception as e:
                messages.error(request, f"Error: {str(e)}")
        else:
            messages.error(request, "Selecciona una película.")

        return redirect('categorias')

    peliculas = films.objects.all().order_by('code')
    return render(request, 'relacionar_pelicula.html', {
        'categoria': cat,
        'peliculas': peliculas
    })


def ver_pelicula(request, code):
    pelicula = get_object_or_404(films, code=code)
    todas_las_reseñas = reviews.objects.filter(filmscode=code).order_by('-reviewDate')

    mi_reseña = None
    if request.user.is_authenticated:
        mi_reseña = reviews.objects.filter(filmscode=code, user=request.user.username).first()

    return render(request, 'ver_pelicula.html', {
        'pelicula': pelicula,
        'reviews': todas_las_reseñas,
        'mi_reseña': mi_reseña,
        'ya_ha_votado': mi_reseña is not None
    })
def mostrar_login(request):
    if request.method == "POST":
        identifier = request.POST.get("usuario", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=identifier, password=password)

        if user is None:
            User = get_user_model()
            try:
                u = User.objects.get(mail__iexact=identifier)
                user = authenticate(request, username=u.username, password=password)
            except User.DoesNotExist:
                user = None

        if user is not None:
            auth_login(request, user)
            return redirect("inicio_admin") if user.role == 'admin' else redirect("inicio")

        messages.error(request, "Usuario o contraseña incorrectos.")
        return render(request, "login.html", status=401)
    return render(request, 'login.html')


def mostrar_register(request):
    if request.method == "POST":
        username = request.POST.get("usuario", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        password_confirm = request.POST.get("password2", "")

        if password != password_confirm:
            messages.error(request, "Las contraseñas no coinciden.")
            return render(request, 'register.html')

        User = get_user_model()
        if User.objects.filter(username=username).exists() or User.objects.filter(mail=email).exists():
            messages.error(request, "El usuario o email ya existe.")
            return render(request, 'register.html')

        try:
            User.objects.create_user(mail=email, username=username, role='cliente', password=password)
            messages.success(request, "Registro completado.")
            return redirect('login')
        except Exception as e:
            messages.error(request, f"Error: {e}")
    return render(request, 'register.html')


def cargar_peliculas_csv(request):
    if request.method == 'POST':
        if 'csvFile' not in request.FILES:
            messages.error(request, "No has seleccionado ningún archivo.")
            return redirect('cargar_csv')

        uploaded_file = request.FILES['csvFile']
        decoded_file = uploaded_file.read().decode('utf-8').splitlines()
        reader = csv.DictReader(decoded_file)

        contador_pelis = 0
        contador_cats = 0

        for row in reader:
            raw_categories = row.get('Categorías', '')
            lista_nombres_categorias = []

            if raw_categories:
                names = raw_categories.split(',')

                for name in names:
                    clean_name = name.strip()
                    if clean_name:
                        lista_nombres_categorias.append(clean_name)
                        if not category.objects.filter(name=clean_name).exists():
                            max_val = category.objects.aggregate(Max('code'))['code__max']
                            new_code = (max_val or 0) + 1

                            category.objects.create(
                                code=new_code,
                                name=clean_name,
                                description="Categoría importada automáticamente desde CSV"
                            )
                            contador_cats += 1
            if not films.objects.filter(code=row['code']).exists():
                films.objects.create(
                    code=row['code'],
                    name=row['Título'],
                    fecha=row['Fecha'],
                    imagen=row['URL Imagen'],
                    categories=lista_nombres_categorias
                )
                contador_pelis += 1
            else:
                pass

        msg = f"Carga completada: {contador_pelis} películas nuevas."
        if contador_cats > 0:
            msg += f" Se crearon {contador_cats} categorías nuevas en la base de datos."

        messages.success(request, msg)
        return redirect('cargar_csv')

    return render(request, 'cargar_csv.html')


@login_required
def guardar_review(request, code):
    if request.method == 'POST':
        comentario = request.POST.get('comentario')
        rating_num = int(request.POST.get('rating'))

        reseña_existente = reviews.objects.filter(
            filmscode=int(code),
            user=request.user.username
        ).first()

        if reseña_existente:
            reseña_existente.rating = rating_num
            reseña_existente.description = comentario
            reseña_existente.reviewDate = datetime.now().strftime("%Y-%m-%d")
            reseña_existente.save()
            messages.success(request, "¡Tu reseña ha sido actualizada!")
        else:
            max_id = reviews.objects.aggregate(Max('id'))['id__max']
            new_id = (max_id or 0) + 1

            reviews.objects.create(
                id=new_id,
                user=request.user.username,
                filmscode=int(code),
                reviewDate=datetime.now().strftime("%Y-%m-%d"),
                rating=rating_num,
                description=comentario
            )
            messages.success(request, "¡Reseña publicada con éxito!")

    return redirect('ver_pelicula', code=code)

@login_required
def lista_rankings(request):
    categorias = category.objects.all()
    return render(request, 'elegir_ranking.html', {'categorias': categorias})


@login_required
def ver_ranking_categoria(request, categoria_name):
    id_ranking = f"{request.user.username}_{categoria_name}"

    ranking_obj = ranking.objects.filter(user=id_ranking).first()

    peliculas_query = films.objects.filter(categories__contains=[categoria_name])

    if ranking_obj and ranking_obj.top_films:
        pelis_dict = {p.code: p for p in peliculas_query}
        peliculas = [pelis_dict[code] for code in ranking_obj.top_films if code in pelis_dict]
        codigos_en_top = set(ranking_obj.top_films)
        extras = [p for p in peliculas_query if p.code not in codigos_en_top]
        peliculas += extras
    else:
        peliculas = peliculas_query

    return render(request, 'ranking_drag.html', {
        'peliculas': peliculas,
        'categoria_name': categoria_name
    })


@login_required
@csrf_exempt
def guardar_orden_ranking(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            codigos_recibidos = data.get('orden', [])
            cat_name = data.get('categoria', '')

            pelis_query = films.objects.filter(code__in=codigos_recibidos)
            mapping_nombres = {str(p.code): p.name for p in pelis_query}
            lista_nombres = [mapping_nombres[str(c)] for c in codigos_recibidos if str(c) in mapping_nombres]

            cat_obj = category.objects.filter(name=cat_name).first()

            rank_obj = ranking.objects.filter(
                user=request.user.username,
                categoryCode=cat_obj.code
            ).first()

            fecha_hoy = datetime.now().strftime("%Y-%m-%d")

            if rank_obj:
                rank_obj.rankingList = lista_nombres
                rank_obj.rankingDate = fecha_hoy
                rank_obj.save()
            else:
                max_id = ranking.objects.aggregate(Max('id'))['id__max']
                new_id = (max_id or 0) + 1
                ranking.objects.create(
                    id=new_id,
                    user=request.user.username,
                    rankingDate=fecha_hoy,
                    categoryCode=cat_obj.code,
                    rankingList=lista_nombres
                )

            return JsonResponse(
                {'status': 'ok', 'redirect_url': '/SafaRank/elegir-ranking/'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)


@login_required
def mis_rankings(request):
    sus_rankings = ranking.objects.filter(user=request.user.username)
    rankings_info = []
    for r in sus_rankings:
        cat = category.objects.filter(code=r.categoryCode).first()
        rankings_info.append({
            'categoria': cat.name if cat else "Desconocida",
            'fecha': r.rankingDate,
            'lista': r.rankingList
        })

    return render(request, 'mis_rankings.html', {'rankings': rankings_info})


@login_required
def eliminar_ranking(request, categoria_nombre):
    cat_obj = category.objects.filter(name=categoria_nombre).first()

    if cat_obj:
        ranking_a_borrar = ranking.objects.filter(
            user=request.user.username,
            categoryCode=cat_obj.code
        ).first()

        if ranking_a_borrar:
            ranking_a_borrar.delete()
            messages.success(request, f"El ranking de {categoria_nombre} ha sido eliminado.")

    return redirect('mis_rankings')


@staff_member_required
def eliminar_review_admin(request, review_id):
    review_obj = get_object_or_404(reviews, pk=review_id)
    film_code = review_obj.filmscode

    review_obj.delete()
    messages.success(request, "Reseña eliminada correctamente.")

    return redirect('ver_pelicula', code=film_code)


@login_required
def lista_estadisticas(request):
    """Muestra las categorías para elegir de cuál ver estadísticas globales."""
    categorias = category.objects.all().order_by('name')
    return render(request, 'lista_estadisticas.html', {'categorias': categorias})


@login_required
def ver_estadistica_detalle(request, categoria_name):
    cat_obj = get_object_or_404(category, name=categoria_name)

    # 1. Obtener películas de la categoría (con el fix para MongoDB)
    peliculas_categoria = films.objects.filter(categories__contains=[categoria_name])
    n_peliculas = peliculas_categoria.count()

    # 2. Obtener rankings
    rankings_usuarios = ranking.objects.filter(categoryCode=cat_obj.code)
    total_usuarios = rankings_usuarios.count()

    # 3. Determinar el número de columnas (posiciones) a mostrar
    # Si hay rankings, usamos el más largo. Si no, usamos el número de películas.
    max_pos = 0
    if total_usuarios > 0:
        for r in rankings_usuarios:
            if len(r.rankingList) > max_pos:
                max_pos = len(r.rankingList)
    else:
        # Si nadie ha votado, mostramos tantas columnas como películas haya
        max_pos = n_peliculas if n_peliculas > 0 else 5

    # 4. Conteo de votos
    conteo = {}
    if total_usuarios > 0:
        for r in rankings_usuarios:
            for index, nombre_peli in enumerate(r.rankingList):
                if nombre_peli not in conteo:
                    conteo[nombre_peli] = [0] * max_pos
                if index < max_pos:
                    conteo[nombre_peli][index] += 1

    # 5. Construcción de resultados
    resultados = []
    for peli in peliculas_categoria:
        votos = conteo.get(peli.name, [0] * max_pos)
        porcentajes = []
        puntos_totales = 0

        for i in range(max_pos):
            v = votos[i] if i < len(votos) else 0
            # SI NO HAY USUARIOS, EL PORCENTAJE ES 0
            p = round((v / total_usuarios) * 100, 1) if total_usuarios > 0 else 0.0
            porcentajes.append(p)
            # Puntuación para el orden
            puntos_totales += v * (max_pos - i)

        resultados.append({
            'pelicula': peli,
            'porcentajes': porcentajes,
            'puntos': puntos_totales
        })

    # 6. Ordenar (si todos tienen 0 puntos, se mantiene el orden por nombre o ID)
    resultados = sorted(resultados, key=lambda x: x['puntos'], reverse=True)

    return render(request, 'ver_estadistica_detalle.html', {
        'categoria': cat_obj,
        'resultados': resultados,
        'total_usuarios': total_usuarios,
        'rango_posiciones': range(1, max_pos + 1)
    })


@staff_member_required
def lista_usuarios(request):
    User = get_user_model()
    usuarios = User.objects.all().order_by('username')

    return render(request, 'lista_usuarios.html', {
        'usuarios': usuarios
    })