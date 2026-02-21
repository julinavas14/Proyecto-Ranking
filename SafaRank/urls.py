from django.urls import path
from .views import (
    cargar_peliculas, mostrar_login, cerrar_sesion, mostrar_register,
    mostrar_inicio_admin, cargar_peliculas_csv, mostrar_categorias,
    crear_categorias, editar_categoria, eliminar_categoria, relacionar_pelicula,
    ver_pelicula, guardar_review, ver_ranking_categoria, guardar_orden_ranking, lista_rankings, mis_rankings,
    eliminar_ranking, eliminar_review_admin, lista_estadisticas, ver_estadistica_detalle, lista_usuarios
)

urlpatterns = [
    path('inicio/', cargar_peliculas, name='inicio'),
    path('login/', mostrar_login, name='login'),
    path('logout/', cerrar_sesion, name='logout'),
    path('register/', mostrar_register, name='register'),
    path('admin_inicio/', mostrar_inicio_admin, name='inicio_admin'),
    path('cargar_csv/', cargar_peliculas_csv, name='cargar_csv'),

    path('categorias/', mostrar_categorias, name='categorias'),
    path('categorias/crear/', crear_categorias, name='crear_categorias'),
    path('categorias/editar/<int:code>/', editar_categoria, name='editar_categoria'),
    path('categorias/eliminar/<int:code>/', eliminar_categoria, name='eliminar_categoria'),
    path('categorias/relacionar/<int:code>/', relacionar_pelicula, name='relacionar_pelicula'),

    path('pelicula/<int:code>/review/', guardar_review, name='guardar_review'),
    path('pelicula/<int:code>/', ver_pelicula, name='ver_pelicula'),

    path('elegir-ranking/', lista_rankings, name='lista_rankings'),
    path('ranking/<str:categoria_name>/', ver_ranking_categoria, name='ver_ranking_categoria'),
    path('guardar-ranking-api/', guardar_orden_ranking, name='guardar_orden_ranking'),
    path('mis-rankings/', mis_rankings, name='mis_rankings'),

    path('eliminar-ranking/<str:categoria_nombre>/', eliminar_ranking, name='eliminar_ranking'),
    path('eliminar-review-admin/<str:review_id>/', eliminar_review_admin, name='eliminar_review_admin'),
    path('estadisticas/', lista_estadisticas, name='lista_estadisticas'),
    path('estadisticas/<str:categoria_name>/', ver_estadistica_detalle, name='ver_estadistica_detalle'),
    path('usuarios/', lista_usuarios, name='lista_usuarios'),
]