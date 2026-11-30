from backend import create_app, db
from backend.models import Comment, Song, LyricVersion, Passage

def test_two_accounts(tmp_path):
 app=create_app({'TESTING':True,'SECRET_KEY':'test','SQLALCHEMY_DATABASE_URI':'sqlite:///'+str(tmp_path/'test.db')})
 with app.app_context():
  db.create_all()
  db.session.add(Song(id=1,provider='test',external_id='1',title='test',artist='test'))
  db.session.add(LyricVersion(id=1,song_id=1,provider='test',digest='a'*64,source_url='https://example.com'))
  db.session.add(Passage(id=1,version_id=1,position=0,text='test fixture'));db.session.commit()
 def send(c,path,method='POST',data=None):
  t=c.get('/api/session').json['csrf_token']
  return c.open('/api'+path,method=method,json=data,headers={'X-CSRFToken':t})
 a,b=app.test_client(),app.test_client()
 for c,name in [(a,'alice'),(b,'bobby')]:
  assert send(c,'/register',data=dict(email=name+'@example.com',username=name,name=name,password='secure-password-123')).status_code==201
  assert send(c,'/login',data=dict(identifier=name,password='secure-password-123')).status_code==200
 assert a.get('/api/home').json['total']==0
 cid=send(a,'/comments',data=dict(passage_id=1,text='private',visibility='private')).json['id']
 assert a.get('/api/home').json['total']==1
 assert a.get('/api/home').json['comment_count']==1
 assert a.get('/api/home').json['items'][0]['comment_count']==1
 assert b.get('/api/home').json['total']==0
 assert b.get('/api/comments/'+str(cid)).status_code==404
 assert b.get('/api/songs/1/comments').json['items']==[]
 assert send(b,'/comments/'+str(cid),'DELETE').status_code==403
 assert send(a,'/friends/2').status_code==200
 assert send(a,'/friends/2','PATCH').status_code==403
 assert send(a,'/friends/2').status_code==409
 assert send(b,'/friends/1','PATCH').status_code==200
 assert b.get('/api/comments/'+str(cid)).status_code==404
 assert b.get('/api/songs/1/comments').json['items']==[]
 assert send(a,'/comments/'+str(cid),'PATCH',dict(text='shared',visibility='friends')).status_code==200
 assert len(b.get('/api/comments?scope=friends').json['items'])==1
 assert len(b.get('/api/songs/1/comments').json['items'])==1
 assert send(b,'/friends/1','DELETE').status_code==200
 assert b.get('/api/comments/'+str(cid)).status_code==404
 assert b.get('/api/songs/1/comments').json['items']==[]
 assert b.get('/api/comments?scope=friends').json['items']==[]
 assert send(a,'/records/1','PUT',dict(rating=5,saved=True)).status_code==200
 assert b.get('/api/records').json['items']==[]
 assert a.patch('/api/profile',json={}).status_code==400
 assert send(a,'/logout').status_code==200
 assert a.get('/api/records').status_code==401
 assert send(a,'/login',data=dict(identifier='alice',password='secure-password-123')).status_code==200
 assert a.get('/api/records').json['items'][0]['saved'] is True

def test_remove_song_from_home_preserves_records_and_is_per_user(tmp_path):
 app=create_app({'TESTING':True,'SECRET_KEY':'test','SESSION_SQLALCHEMY_TABLE':'home_test_sessions','SQLALCHEMY_DATABASE_URI':'sqlite:///'+str(tmp_path/'home.db')})
 with app.app_context():
  db.create_all()
  db.session.add(Song(id=1,provider='test',external_id='1',title='Test',artist='Artist'))
  db.session.add(LyricVersion(id=1,song_id=1,provider='test',digest='a'*64,source_url='https://example.com'))
  db.session.add(Passage(id=1,version_id=1,position=0,text='Test lyric'))
  db.session.commit()

 def headers(client):
  return {'X-CSRFToken':client.get('/api/session').json['csrf_token']}

 a,b=app.test_client(),app.test_client()
 for client,name in ((a,'alice'),(b,'bobby')):
  account=dict(email=name+'@example.com',username=name,name=name,password='secure-password-123')
  assert client.post('/api/register',json=account,headers=headers(client)).status_code==201
  assert client.post('/api/login',json=dict(identifier=name,password=account['password']),headers=headers(client)).status_code==200

 with app.app_context():
  # Earlier data can have a comment without a corresponding UserSong row.
  db.session.add(Comment(user_id=1,passage_id=1,text='Older comment',visibility='friends'))
  db.session.commit()

 def update(client,**data):
  return client.put('/api/records/1',json=data,headers=headers(client))

 assert a.get('/api/home').json['total']==1
 assert a.get('/api/songs/1').json['home_hidden'] is False
 assert update(a,home_hidden='true').status_code==400
 assert update(a,home_hidden=True).status_code==200
 assert update(b,recorded=True).status_code==200
 assert update(a,rating=5,saved=True,recorded=True).status_code==200
 assert a.post('/api/comments',json=dict(passage_id=1,text='New comment'),headers=headers(a)).status_code==201
 assert update(a,home_hidden=True).status_code==200
 assert a.get('/api/home').json==dict(items=[],pages=0,total=0,comment_count=2)
 assert b.get('/api/home').json['total']==1
 assert a.get('/api/songs/1').json['home_hidden'] is True
 assert b.get('/api/songs/1').json['home_hidden'] is False
 assert a.get('/api/songs').json['items'][0]['id']==1
 assert a.get('/api/records').json['items']==[dict(song_id=1,rating=5,saved=True,recorded=True)]
 assert [c['text'] for c in a.get('/api/comments').json['items']]==['New comment','Older comment']
 assert update(a,recorded=True,home_hidden=False).status_code==200
 assert a.get('/api/songs/1').json['home_hidden'] is False
 assert a.get('/api/home').json['items'][0]['comment_count']==2

def test_delete_song_record_keeps_catalog_and_other_users_data(tmp_path):
    app = create_app({
        'TESTING': True,
        'SECRET_KEY': 'test',
        'SESSION_SQLALCHEMY_TABLE': 'delete_record_sessions',
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///' + str(tmp_path / 'delete.db'),
    })
    with app.app_context():
        db.create_all()
        db.session.add_all([
            Song(id=sid, provider='test', external_id=str(sid), title=f'Song {sid}', artist='Artist')
            for sid in (1, 2)
        ])
        db.session.add_all([
            LyricVersion(id=vid, song_id=sid, provider='test', digest=str(vid) * 64,
                         source_url='https://example.com')
            for vid, sid in ((1, 1), (2, 1), (3, 2))
        ])
        db.session.add_all([
            Passage(id=vid, version_id=vid, position=0, text=f'Lyric {vid}') for vid in (1, 2, 3)
        ])
        db.session.commit()

    def request(client, method, path, **data):
        token = client.get('/api/session').json['csrf_token']
        return client.open('/api' + path, method=method, json=data or None, headers={'X-CSRFToken': token})

    a, b = app.test_client(), app.test_client()
    for client, name in ((a, 'alice'), (b, 'bobby')):
        account = dict(email=name + '@example.com', username=name, name=name, password='test-password')
        assert request(client, 'POST', '/register', **account).status_code == 201
        assert request(client, 'POST', '/login', identifier=name, password=account['password']).status_code == 200
    assert request(a, 'POST', '/friends/2').status_code == 200
    assert request(b, 'PATCH', '/friends/1').status_code == 200

    for client, passage, comment, privacy in (
        (a, 1, 'Old private comment', 'private'),
        (a, 2, 'Shared comment', 'friends'),
        (a, 3, 'Other song', 'private'),
        (b, 2, 'Other user', 'private'),
    ):
        assert request(client, 'POST', '/comments', passage_id=passage,
                       text=comment, visibility=privacy).status_code == 201
    assert request(a, 'PUT', '/records/1', rating=5, saved=True, home_hidden=True).status_code == 200
    assert request(b, 'PUT', '/records/1', rating=3, saved=True).status_code == 200
    assert len(b.get('/api/comments?scope=friends').json['items']) == 1

    assert a.delete('/api/records/1').status_code == 400
    assert request(app.test_client(), 'DELETE', '/records/1').status_code == 401
    assert request(a, 'DELETE', '/records/1').status_code == 200
    assert request(a, 'DELETE', '/records/1').status_code == 200
    assert [r['song_id'] for r in a.get('/api/records').json['items']] == [2]
    assert [r['id'] for r in a.get('/api/home').json['items']] == [2]
    assert [c['text'] for c in a.get('/api/comments').json['items']] == ['Other song']
    assert b.get('/api/comments?scope=friends').json['items'] == []
    assert [c['text'] for c in b.get('/api/comments').json['items']] == ['Other user']
    detail = b.get('/api/songs/1').json
    assert detail['rating'] == 3 and detail['saved'] and detail['passages']

    assert request(a, 'PUT', '/records/1', recorded=True).status_code == 200
    detail = a.get('/api/songs/1').json
    assert detail['recorded'] and not detail['saved'] and detail['rating'] is None and detail['comment_count'] == 0

def test_password_minimum_eight(tmp_path):
 app=create_app({'TESTING':True,'SECRET_KEY':'test','SESSION_SQLALCHEMY_TABLE':'password_test_sessions','SQLALCHEMY_DATABASE_URI':'sqlite:///'+str(tmp_path/'password.db')})
 with app.app_context(): db.create_all()
 c=app.test_client()
 token=c.get('/api/session').json['csrf_token']
 def register(password):
  return c.post('/api/register',json=dict(email='eight@example.com',username='eight',name='Eight',password=password),headers={'X-CSRFToken':token})
 assert register('1234567').status_code==400
 assert register('12345678').status_code==201
 assert c.post('/api/login',json=dict(identifier='eight',password='12345678'),headers={'X-CSRFToken':token}).status_code==200
