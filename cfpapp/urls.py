from .import views
from django.urls import path

urlpatterns=[

    path("adminlogin/",views.adminlogin,name="adminlogin"),
    path("adminhome/",views.adminhome,name="adminhome"),
    path("adminlogout/",views.adminlogout,name="adminlogout"),
    path('adminchangepassword/', views.adminchangepassword, name='adminchangepassword'),
    path('backerlist',views.backerlist, name="backerlist"),
    path('founderlist',views.founderlist, name="founderlist"),
    path('category/',views.category,name="category"),
    path('editcategory/<int:id>/',views.editcategory,name="editcategory"),
    path('deletecategory/<int:id>/',views.deletecategory,name="deletecategory"),
    path('admincampaigns/',views.admincampaigns,name="admincampaigns"),
    path('approvecampaign/<int:id>/',views.approvecampaign,name="approvecampaign"),
    path('rejectcampaign/<int:id>/',views.rejectcampaign,name="rejectcampaign"),
    path('admincontributions/',views.admincontributions,name="admincontributions"),
    


    #Founder module signup and login
    path('foundersignup/', views.foundersignup, name='foundersignup'),
    path('founderblock/<int:id>/', views.blockfounder, name='blockfounder'),
    path('founderunblock/<int:id>/', views.unblockfounder, name='unblockfounder'),
    path("founderhome/",views.founderhome,name="founderhome"),
    path('startup/', views.startup, name='startup'),
    path('rewardtier/<int:id>/', views.rewardtier, name='rewardtier'),
    path('foundermycampaigns/', views.foundermycampaigns, name='foundermycampaigns'),
    path('editcampaign/<int:id>/', views.editcampaign, name='editcampaign'),
    path('postupdate/<int:id>/', views.postupdate, name='postupdate'),
    path('deletecampaign/<int:id>/', views.deletecampaign, name='deletecampaign'),
    path('foundercampaigndetails/<int:id>/', views.foundercampaigndetails, name='foundercampaigndetails'),
    path('founderallcampaigns/', views.founderallcampaigns, name='founderallcampaigns'),
    path('founderallcampaignsdetails/<int:id>/', views.founderallcampaigndetails, name='founderallcampaigndetails'),
    path('foundermanagerewards/', views.foundermanagerewards, name='foundermanagerewards'),

    path('foundercontributions/', views.foundercontributions, name='foundercontributions'),
    path('userlogin/', views.userlogin, name='userlogin'),
    path('founderchangepassword/', views.founderchangepassword, name='founderchangepassword'),

    #Backer module signup and login
    path('backersignup/', views.backersignup, name='backersignup'),
    path('backerblock/<int:id>/', views.blockbacker, name='blockbacker'),
    path('backerunblock/<int:id>/', views.unblockbacker, name='unblockbacker'),
    path("backerhome/",views.backerhome,name="backerhome"),
    path('backerchangepassword/', views.backerchangepassword, name='backerchangepassword'),
    path("backercampaigns/",views.backercampaigns,name="backercampaigns"),
    path('backercampaigndetails/<int:id>/', views.backercampaigndetails, name='backercampaigndetails'),
    path('fundcampaign/<int:id>/', views.fundcampaign, name='fundcampaign'),
    path('backerinvestments/', views.backerinvestments, name='backerinvestments'),
    path('backerrewardtracker/', views.backerrewardtracker, name='backerrewardtracker'),


    

    #Logout function for both users
    path("userlogout/",views.userlogout,name="userlogout"),


    path('createcampaign/', views.createcampaign, name='createcampaign'),
    path('equitycampaign/', views.equitycampaign, name='equitycampaign'),
    path('rewardcampaign/', views.rewardcampaign, name='rewardcampaign'),



    path('demo/', views.demo, name='demo'),
]